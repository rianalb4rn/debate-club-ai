# DoraHacks submission — Debate Club AI (Mozilla Otari Hackathon #1)

Submit at: https://dorahacks.io/hackathon/mozilla-jam-sesh-1/build
Deadline: 3 Dec 2026, 11:59 WIB. Team: solo (rianalb4rn / Jaegyeon).
SUBMITTED 1 Dec ~19:38 WIB: https://dorahacks.io/build/52824 — status Under Review.

## Fields

- **Project name:** Debate Club AI
- **Tagline:** Two AI debaters argue a motion, one AI judge picks the winner —
  every model call routed through the Otari gateway.
- **GitHub repo:** https://github.com/rianalb4rn/debate-club-ai
- **Demo video:** https://www.youtube.com/watch?v=ao3G54d_1QE (Unlisted, 58 detik, channel YouTube "X Anjing" @XAnjing-y5x — dibuat 1 Des saat upload karena akun belum punya channel)
- **Description (paste):**
  Debate Club AI is a web app where two AI personas (PRO and CON) debate any
  motion in Indonesian, then an AI judge scores both sides on Argument,
  Evidence, Rebuttal and Style and declares a winner. The agent itself holds
  no provider key and talks to no model provider directly: every completion
  goes through Otari, Mozilla AI's open-source gateway, which owns routing,
  budgets and usage tracking. The demo runs on a local Otari gateway with a
  free DeepSeek model behind it (TokenRouter), proving the agent works with
  any OpenAI-compatible provider plugged into Otari.
- **How it uses Otari (paste):**
  The agent calls only the gateway's OpenAI-compatible
  POST /api/v1/chat/completions endpoint with an Otari API key. The gateway
  resolves the model alias, enforces the budget, and records usage. Switching
  models means changing one alias in the gateway config — the agent code does
  not change.

## Live proof (tested 1 Dec 2026)

- Gateway: migrate + serve + health OK; one test completion through
  TokenRouter DeepSeek (137 tokens).
- Full debate end-to-end: "Salah lebih hebat dari Henry", 2 rounds,
  5 messages, judge verdict "PEMENANG: CON" with per-category scores.
