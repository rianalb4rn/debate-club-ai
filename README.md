# Debate Club AI

Two AI debaters argue a motion, one AI judge picks the winner. Every model
call is routed through **Otari**, Mozilla AI's open-source gateway
([otari.ai](https://otari.ai), [github.com/mozilla-ai/otari](https://github.com/mozilla-ai/otari)),
so the gateway owns routing, budgets and usage tracking. The agent itself
holds no provider key and talks to no model provider directly.

Built for the **Mozilla Otari Hackathon — Developers Wilding Jam Sesh #1**
(DoraHacks, deadline 3 Dec 2026).

## How a debate works

1. You type a motion, e.g. `Salah lebih hebat dari Henry`, and pick 2–4 rounds.
2. **PRO** (supporting) and **CON** (opposing) take turns. Round 1 is opening
   statements; later rounds are rebuttals of the opponent's last argument plus
   one new point. Each turn is capped at ~150 words.
3. **JUDGE** reads the full transcript, scores both sides 0–10 on Argument,
   Evidence, Rebuttal and Style, and declares a winner with reasons.

Personas debate in Indonesian by default (the prompts live in `debate.py`).

## Run it

Requirements: Python 3.11+ and a running Otari gateway with at least one
provider configured. No third-party Python packages needed (stdlib only).

```bash
# 1. Start the Otari gateway (see otari docs). Example provider: any
#    OpenAI-compatible backend, e.g. a free model behind a custom api_base.
# 2. Create an Otari API key (dashboard or POST /api/v1/keys with the master key).
# 3. Point the agent at your gateway:
export OTARI_BASE_URL=http://127.0.0.1:8000/api/v1
export OTARI_API_KEY=tk-your-otari-key
export OTARI_MODEL=tokenrouter:deepseek/deepseek-v4.1-flash-1017-free
# 4. Serve:
python3 app.py
# Open http://127.0.0.1:8080
```

Environment variables:

| Variable | Default | Meaning |
| --- | --- | --- |
| `OTARI_BASE_URL` | `http://127.0.0.1:8000/api/v1` | Otari gateway API root |
| `OTARI_API_KEY` | _(empty)_ | Otari API key for the agent |
| `OTARI_MODEL` | `tokenrouter:deepseek/deepseek-v4.1-flash-1017-free` | Model name as Otari exposes it |
| `OTARI_CALL_TIMEOUT` | `180` | Seconds per model call |
| `PORT` | `8080` | Web UI port |

## API

- `GET /` — web UI
- `GET /api/health` — server status + Otari gateway reachability
- `POST /api/debates` `{"topic": "...", "rounds": 3}` — start a debate
- `GET /api/debates/<id>` — debate state (messages so far, status, winner)

## Files

- `app.py` — stdlib web server + JSON API
- `debate.py` — debate engine (personas, turns, judge, Otari client)
- `static/index.html` — the UI

## License

MIT — see `LICENSE`.
