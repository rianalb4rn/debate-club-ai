"""Debate Club AI engine: two debaters + one judge, all calls via the Otari gateway.

Every model call goes through Otari's OpenAI-compatible endpoint, so the
gateway owns routing, budgets and usage tracking. The engine itself holds no
model key and talks to no provider directly.
"""

from __future__ import annotations

import json
import os
import re
import urllib.error
import urllib.request

BASE_URL = os.environ.get("OTARI_BASE_URL", "http://127.0.0.1:8000/api/v1")
API_KEY = os.environ.get("OTARI_API_KEY", "")
MODEL = os.environ.get(
    "OTARI_MODEL", "tokenrouter:deepseek/deepseek-v4.1-flash-1017-free"
)
CALL_TIMEOUT = int(os.environ.get("OTARI_CALL_TIMEOUT", "180"))


def chat(messages: list[dict], model: str | None = None) -> str:
    """One chat completion through the Otari gateway."""
    payload = {
        "model": model or MODEL,
        "messages": messages,
        "temperature": 0.8,
    }
    req = urllib.request.Request(
        f"{BASE_URL}/chat/completions",
        data=json.dumps(payload).encode(),
        headers={"Content-Type": "application/json", "Otari-Key": API_KEY},
        method="POST",
    )
    try:
        with urllib.request.urlopen(req, timeout=CALL_TIMEOUT) as resp:
            body = json.loads(resp.read())
    except urllib.error.HTTPError as err:
        detail = err.read().decode("utf-8", errors="replace")
        raise RuntimeError(f"Otari gateway returned HTTP {err.code}: {detail}") from err
    except urllib.error.URLError as err:
        raise RuntimeError(f"Cannot reach the Otari gateway at {BASE_URL}: {err}") from err
    return body["choices"][0]["message"]["content"].strip()


PRO_SYSTEM = (
    "Kamu adalah pendebat PRO dalam klub debat. Kamu MENDUKUNG mosi yang diberikan. "
    "Gayamu lugas, gaul, tajam tapi sopan. Setiap giliran maksimal 150 kata. "
    "Pakai fakta konkret kalau bisa. Di ronde rebuttal, tanggapi langsung argumen "
    "terakhir lawan sebelum menambah satu poin baru."
)

CON_SYSTEM = (
    "Kamu adalah pendebat CON dalam klub debat. Kamu MENENTANG mosi yang diberikan. "
    "Gayamu lugas, gaul, tajam tapi sopan. Setiap giliran maksimal 150 kata. "
    "Pakai fakta konkret kalau bisa. Di ronde rebuttal, tanggapi langsung argumen "
    "terakhir lawan sebelum menambah satu poin baru."
)

JUDGE_SYSTEM = (
    "Kamu adalah juri debat yang adil dan tidak memihak. Baca seluruh transkrip, "
    "lalu nilai kedua sisi dari 0 sampai 10 untuk: Argumen, Bukti, Rebuttal, Gaya. "
    "Jawabanmu HARUS dimulai dengan satu baris persis seperti ini: "
    "'PEMENANG: PRO' atau 'PEMENANG: CON'. "
    "Setelah baris itu, tulis skor masing-masing sisi dan satu paragraf alasan "
    "kenapa pemenang layak menang. Bahasa Indonesia, maksimal 200 kata setelah baris pemenang."
)


def _turn_prompt(topic: str, transcript: str, turn: str) -> str:
    if turn == "opening":
        return (
            f"Mosi debat: {topic}\n\n"
            "Ini giliran pembuka kamu. Sampaikan argumen pembuka terkuatmu dalam "
            "maksimal 150 kata."
        )
    return (
        f"Mosi debat: {topic}\n\nTranskrip sejauh ini:\n{transcript}\n\n"
        "Ini giliran rebuttal kamu. Tanggapi argumen terakhir lawan, lalu tambah "
        "satu poin baru. Maksimal 150 kata."
    )


def run_debate(topic: str, rounds: int = 3, on_message=None) -> dict:
    """Run a full debate. on_message(role, text) is called after every turn."""
    transcript: list[dict] = []

    def say(role: str, text: str) -> None:
        transcript.append({"role": role, "text": text})
        if on_message:
            on_message(role, text)

    for round_no in range(1, rounds + 1):
        turn = "opening" if round_no == 1 else "rebuttal"
        history = "\n".join(f"{m['role']}: {m['text']}" for m in transcript)
        pro_text = chat(
            [
                {"role": "system", "content": PRO_SYSTEM},
                {"role": "user", "content": _turn_prompt(topic, history, turn)},
            ]
        )
        say("PRO", pro_text)
        history = "\n".join(f"{m['role']}: {m['text']}" for m in transcript)
        con_text = chat(
            [
                {"role": "system", "content": CON_SYSTEM},
                {"role": "user", "content": _turn_prompt(topic, history, turn)},
            ]
        )
        say("CON", con_text)

    full = "\n".join(f"{m['role']}: {m['text']}" for m in transcript)
    verdict = chat(
        [
            {"role": "system", "content": JUDGE_SYSTEM},
            {
                "role": "user",
                "content": f"Mosi debat: {topic}\n\nTranskrip lengkap:\n{full}\n\nBerikan putusanmu.",
            },
        ]
    )
    match = re.search(r"PEMENANG:\s*(PRO|CON)", verdict, re.IGNORECASE)
    winner = match.group(1).upper() if match else "UNKNOWN"
    say("JUDGE", verdict)
    return {"topic": topic, "rounds": rounds, "messages": transcript, "winner": winner}
