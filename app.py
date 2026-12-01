"""Debate Club AI web server (Python standard library only).

Serves the UI and a tiny JSON API. Debates run in a background thread so the
UI can poll for new turns while the model thinks.

    OTARI_BASE_URL  gateway base URL (default http://127.0.0.1:8000/api/v1)
    OTARI_API_KEY   Otari API key created through the gateway dashboard/API
    OTARI_MODEL     model name as Otari exposes it
    PORT            port to listen on (default 8080)
"""

from __future__ import annotations

import json
import os
import threading
import traceback
import urllib.error
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from urllib.parse import urlsplit
from uuid import uuid4

import debate

BASE_URL = os.environ.get("OTARI_BASE_URL", "http://127.0.0.1:8000/api/v1")
PORT = int(os.environ.get("PORT", "8080"))
STATIC_DIR = Path(__file__).parent / "static"

DEBATES: dict[str, dict] = {}
LOCK = threading.Lock()


def gateway_health() -> dict:
    """Check the Otari gateway is reachable (health probe, no key needed)."""
    try:
        with urllib.request.urlopen(f"{BASE_URL}/health", timeout=5) as resp:
            body = json.loads(resp.read())
        return {"reachable": True, "status": body.get("status", "unknown")}
    except Exception as err:  # gateway down, wrong URL, ...
        return {"reachable": False, "status": str(err)}


def run_debate_thread(debate_id: str, topic: str, rounds: int) -> None:
    def on_message(role: str, text: str) -> None:
        with LOCK:
            record = DEBATES.get(debate_id)
            if record is not None:
                record["messages"].append({"role": role, "text": text})

    try:
        result = debate.run_debate(topic, rounds=rounds, on_message=on_message)
        with LOCK:
            record = DEBATES.get(debate_id)
            if record is not None:
                record["status"] = "done"
                record["winner"] = result["winner"]
    except Exception:
        with LOCK:
            record = DEBATES.get(debate_id)
            if record is not None:
                record["status"] = "error"
                record["error"] = traceback.format_exc(limit=3)


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *args):  # keep the console quiet
        pass

    def _json(self, status: int, payload: dict) -> None:
        body = json.dumps(payload).encode()
        self.send_response(status)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self) -> None:  # noqa: N802
        # Strip any query string (e.g. /?topic=...&autostart=1) before routing.
        path = urlsplit(self.path).path
        if path == "/":
            self._static("index.html", "text/html")
        elif path == "/api/health":
            self._json(200, {"ok": True, "otari": gateway_health()})
        elif path == "/api/debates":
            with LOCK:
                debates = [
                    {"id": r["id"], "topic": r["topic"], "rounds": r["rounds"],
                     "status": r["status"], "messages": len(r["messages"]),
                     "winner": r["winner"]}
                    for r in DEBATES.values()
                ]
            self._json(200, {"debates": debates})
        elif path.startswith("/api/debates/"):
            debate_id = path.split("/api/debates/")[1].split("/")[0]
            with LOCK:
                record = DEBATES.get(debate_id)
            if record is None:
                self._json(404, {"error": "debate not found"})
            else:
                self._json(200, record)
        else:
            self._json(404, {"error": "not found"})

    def do_POST(self) -> None:  # noqa: N802
        if self.path != "/api/debates":
            self._json(404, {"error": "not found"})
            return
        length = int(self.headers.get("Content-Length") or 0)
        try:
            payload = json.loads(self.rfile.read(length) or b"{}")
        except json.JSONDecodeError:
            self._json(400, {"error": "invalid JSON"})
            return
        topic = str(payload.get("topic", "")).strip()
        if not topic:
            self._json(400, {"error": "topic is required"})
            return
        rounds = payload.get("rounds", 3)
        try:
            rounds = max(1, min(5, int(rounds)))
        except (TypeError, ValueError):
            rounds = 3
        debate_id = uuid4().hex[:12]
        record = {
            "id": debate_id,
            "topic": topic,
            "rounds": rounds,
            "status": "running",
            "messages": [],
            "winner": None,
        }
        with LOCK:
            DEBATES[debate_id] = record
        threading.Thread(
            target=run_debate_thread, args=(debate_id, topic, rounds), daemon=True
        ).start()
        self._json(201, record)

    def _static(self, name: str, content_type: str) -> None:
        path = STATIC_DIR / name
        if not path.exists():
            self._json(404, {"error": "not found"})
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)


if __name__ == "__main__":
    server = ThreadingHTTPServer(("127.0.0.1", PORT), Handler)
    print(f"Debate Club AI listening on http://127.0.0.1:{PORT}")
    print(f"Otari gateway: {BASE_URL} (health: {gateway_health()})")
    server.serve_forever()
