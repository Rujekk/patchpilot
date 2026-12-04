# PatchPilot — Autonomous API & Webhook Incident Self-Healer

Zyrelyx Global AI Hackathon entry (Devpost draft ID **1328607**, elsanani,
solo). Deadline **7 Dec 2026 13:00 WITA**; internal submit target
**7 Dec ≤ 11:00 WITA**. Judging 8–12 Dec, winners 13 Dec.

## What it does

A provider breaking change (renamed field, new timestamp format, new enum
value) breaks an API/webhook consumer. PatchPilot:

1. **Reproduces** the failure for real — runs the scenario pytest suite in a
   throwaway sandbox copy (must FAIL before the patch).
2. **Diagnoses** with a real LLM (Gemini `gemini-2.5-flash`, server key) —
   structured plan + confidence score.
3. **Drafts a patch** with the LLM, applies it inside the sandbox only
   (path-allowlisted, dangerous imports blocked).
4. **Verifies** by re-running the real test suite. PASS → `SHIPPED` with a
   unified diff + audit trail; fail twice or confidence < 0.6 → `ESCALATED`
   with a human brief. No unverified patch ever ships.

State machine: `INTAKE → PLANNING → EXECUTING → VERIFYING → (SELF_HEAL ≤2)
→ SHIPPED | ESCALATED`. Live rate limit: **5 runs/hour/IP** (SQLite).

**Honesty rules (mandatory):** Live mode calls a real LLM only. Without
`LLM_API_KEY` the API returns 503 and the dashboard shows Live disabled —
there is no canned-output mode anywhere.

## Bundled incident scenarios (`scenarios/`)

| id | incident | pre-patch test |
|---|---|---|
| `field-rename` | provider renames `amount_total` → `total_amount` | `test_new_payload` FAILS (KeyError) |
| `timestamp-format` | `created_at` ISO-8601 → epoch seconds | `test_new_payload` FAILS (TypeError) |
| `new-enum` | provider adds status `partially_refunded` | `test_new_payload` FAILS (KeyError) |

## Run locally (3 steps)

```bash
python3 -m venv .venv && .venv/bin/pip install -r requirements.txt
LLM_API_KEY=<key dari Tuan Raja, jangan commit> .venv/bin/uvicorn app.main:app --port 8000
# open http://127.0.0.1:8000 — pick a scenario, Run Live healing
```

Without a key, `/health` reports `live_configured: false` and
`POST /runs` honestly returns 503.

## Tests (verified 5 Dec 2026)

```bash
.venv/bin/python -m pytest tests/ scenarios/ -q
# 13 passed + 3 failed — the 3 failures are the EXPECTED pre-patch
# test_new_payload failures of the unpatched consumers (by design).
# Pipeline tests (10) all pass: full SHIPPED loop per scenario (mocked
# LLM transport), safety blocks, low-confidence escalation, no-key 503.
```

## Deploy (Render, free)

`render.yaml` is included. Set `LLM_API_KEY` in the Render dashboard
(env var, never in the repo). `Dockerfile` included as an alternative.

## Status — 5 Dec 2026 (build day 1)

- [x] Spec + architecture locked; platform gate verified clear (2 Dec).
- [x] FastAPI backend + SSE audit feed + dashboard (Diff & Verification
      Proof panel) + 3 real scenarios + pipeline + tests, all verified.
- [ ] Deploy to Render + set `LLM_API_KEY` (key value is NOT stored
      anywhere — supplied by Tuan Raja at deploy time).
- [ ] Live end-to-end run against real Gemini on all 3 scenarios.
- [ ] Demo video 2–4 min + Devpost submit (draft 1328607) by 7 Dec 11:00 WITA.
