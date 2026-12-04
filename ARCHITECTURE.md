# PatchPilot — Autonomous API & Webhook Incident Self-Healer (lean build)

**Concept OVERRIDDEN by Tuan Raja 2026-12-01 11:15 WITA (mandatory):** niche is NOT generic bug triage. PatchPilot detects payload errors / breaking changes in APIs & webhooks, reproduces the incident in a sandbox, writes a code patch automatically, verifies the fix with unit tests, and emits an audit-ready incident report.

## What it is
An autonomous SaaS agent that ingests a failing webhook/API payload incident (provider changed a field name, a timestamp format, a new enum value), reproduces the failure against the consumer service in a sandbox, diagnoses the root cause, drafts and applies a patch to the consumer code, re-runs the test suite to verify, and either ships the verified patch with a full audit trail or escalates to a human with a confidence-scored incident brief.

## Bundled incident scenarios (real code, real tests)
1. **Field rename** — payment provider renames `amount_total` → `total_amount`; consumer crashes with KeyError.
2. **Timestamp format change** — ISO-8601 string becomes epoch seconds; parser throws.
3. **New enum value** — provider adds status `partially_refunded`; strict switch/mapping raises.
Each scenario ships: consumer service code, incoming payload samples (old + new), and a pytest suite that FAILS before the patch and must PASS after.

## Mandatory demo rules (his override, 2026-12-01)
- **Real live execution only — no fake/hardcoded output.** In Live mode the Planner/Diagnostician/Critic steps call a REAL LLM API (server-side free-tier key, env `LLM_API_KEY`, never in repo/chat). Diagnosis and patch drafting therefore differ per input.
- **Rate limit: 5 Live runs / hour / IP** (SQLite counter, enforced server-side, shown honestly in the UI).
- If no key is configured, Live mode is visibly disabled with an honest notice — the system never simulates LLM output.
- The reproduce → patch → test-verify loop itself always executes for real in the sandbox (tests genuinely run in both modes).

## Orchestration graph (explicit state machine)
States: `INTAKE → PLANNING → EXECUTING → VERIFYING → (SELF_HEAL retry ≤2) → SHIPPED | ESCALATED`

- **Planner agent** — parses the issue, classifies severity/root-cause area, emits a step plan (structured JSON). Confidence scored per plan.
- **Executor agent** — runs plan steps against tools: `read_file`, `search_code`, `apply_patch`, `run_tests` (all inside a sandboxed workspace copy; no network, no destructive ops).
- **Critic/Verifier agent** — re-runs the failing test + regression suite, checks the diff for scope creep and invariant breaks; verdict PASS/FAIL with reasons.
- **Confidence gate** — if plan confidence < 0.6 or verifier fails twice → `ESCALATED` with a human-readable brief (what was tried, what failed, recommended next step). Otherwise `SHIPPED` with patch + audit trail.

## Modes
- **Live mode (primary demo path)** — server-side free-tier LLM key from env; Planner diagnoses the incident from the real payload + stack trace, drafts the patch, Critic reviews it; Executor applies it in the sandbox and the test suite verifies. Rate-limited 5 runs/hour/IP.
- **BYOK mode (optional)** — judge pastes their own OpenAI-compatible key; same pipeline, key used per-request only, never stored, does not consume the server quota.
- There is NO canned-output mode. Without any key, the UI offers scenario browsing and the incident reports of past verified runs (clearly labeled as records), and Live stays disabled.

## Telemetry UI
Single-page dashboard streaming Server-Sent Events: per-step timeline (agent, tool, args hash, latency, token usage), state-machine position, confidence meter, downloadable audit-trail JSON — plus the mandatory **"Diff & Verification Proof" panel**: side-by-side before/after code diff of exactly what the agent changed, with the test suite's `PASS`/`FAIL` status updating in real time as verification runs.

## Stack (zero-cost)
- Backend: Python 3.12 + FastAPI, SSE streaming, SQLite audit log. No external services required.
- Frontend: one static HTML/Tailwind page served by the backend (also deployable standalone for the sandbox demo).
- Tests: pytest — orchestrator state transitions, sandbox tool safety, verifier verdicts, API smoke.
- Deploy: `render.yaml` (Render free), `Dockerfile`, `vercel.json` note; 3-step README setup.

## Safety rails (by design, stated in README)
Sandbox workspace is a throwaway copy; patch application is path-allowlisted; test commands are allowlisted; every tool call is logged with inputs/outputs hashes; escalation instead of guessing when confidence is low.
