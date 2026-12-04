# Zyrelyx Global AI Hackathon — Official Spec (verified 2026-12-01 from Devpost)

Source: https://zyrelyx-global-ai-hackathon.devpost.com/ + /rules (read live 2026-12-01 11:05 WITA)

## Event
- Organizer: Zyrelyx. Online, Devpost. Contact: support@zyrelyx.com (as shown on page).
- Round 1 — Open Global Sprint: **Dec 1–7, 2026** (all building + submission inside this window).
- Judging: Dec 8–12, 2026. **Winners announced Dec 13, 2026.**
- Prize as displayed on the public page: **$15,000 in cash — 1 winner** (winner-take-all display; no category split shown).
- **DEADLINE CONFIRMED (registered-participant view, 2026-12-01 13:05 WITA): Dec 7, 2026 @ 1:00 PM GMT+8 = 13:00 WITA.** Internal submit target: **Dec 7, 11:00 WITA at the latest.** Judging Dec 8 11:30 – Dec 12 19:30 GMT+8; winners Dec 13 11:30 GMT+8.
- **REGISTRATION DONE 2026-12-01** (elsanani, solo, "Thanks for registering!"). Empty Devpost draft created: submission ID **1328607** — nothing entered, nothing submitted.
- **PRIZE CONFLICT (organizer's own pages disagree — UNRESOLVED):** public page "$15,000 — 1 winner" vs registered Rules/Resources view: **three tracks × $1,000** (Best AI Agent Built on Zyrelyx / Best Autonomous SaaS App / Best Social Impact AI) + 3× AWS credits + internship opportunities. Do not quote any figure as settled.
- **RUBRIC CONFLICT (unresolved):** public rules page 35/25/25/15 (below) vs registered view: Innovation & Creativity 20 / Technical Execution 25 / Real-World Impact 20 / Product Design & UX 15 / Presentation 20.
- **⚠️ OPEN GATE — verify before building:** registered Rules state **"You must build your project using the Zyrelyx platform."** What that platform is, and whether a standalone app qualifies, must be established before the Dec 5 build.
- **Submission form fully mapped:** name ≤60 chars; elevator pitch ≤200; About (Markdown); Built-with ≤25 tags; **video demo link REQUIRED** (Resources: target 2–4 min, YouTube/Vimeo, public or unlisted); **file upload REQUIRED in Additional info (zip ≤35 MB, judges-only)** — plan: zip of the repo; Try-it-out links optional; live demo must work in incognito; public repo + working README required; NO track-choice field exists despite the rules mentioning a "primary track".

## Rubric (weighted)
- Technical Architecture & Engineering Depth — **35%** (system design, modularity, orchestration of models/APIs/data, error handling, production readiness)
- Innovation & Originality — **25%** (differentiation from generic wrappers)
- Real-World Utility & Scalability — **25%**
- Execution & Demo Clarity — **15%** (working end-to-end prototype, documentation, walkthrough video)

## Rules that bind us
- ALL core code/prompts/agent logic must be developed **during Dec 1–7, 2026**. Open-source libraries, frameworks, public APIs, pre-trained models, starter templates allowed if credited/disclosed.
- Individual or team ≤4; one person = one project.
- Participants retain IP; Zyrelyx gets a non-exclusive showcase license.
- Pre-existing commercial products submitted as new builds, fabricated demo results/metrics, plagiarism → disqualification.
- Incomplete submissions (missing required links/media after deadline) may be disqualified.
- "What makes a strong build" (organizer's own words): live deployment + clean inspectable source > claims/mockups; thoughtful model/tool integration with failure/rate-limit handling; practical value; concise architecture explanation + focused demo video of the system actually running.

## Our entry (LEAN scope — his decision "ramping" 2026-12-01 11:08 WITA)
- Concept (as overridden by Tuan Raja 2026-12-01 11:15 WITA): **PatchPilot — Autonomous API & Webhook Incident Self-Healer** (detects payload errors/breaking changes → reproduces in sandbox → LLM writes the patch → unit tests verify → audit-ready incident report). Multi-agent: Planner/Diagnostician → Executor → Critic/Verifier, confidence threshold + human escalation. **Mandatory: real LLM calls in demo (server-side free-tier key, 5 runs/hour/IP rate limit), no canned output; "Diff & Verification Proof" panel with before/after diff + live PASS/FAIL.**
- Calendar guardrails: Solana Perps stays primary Dec 1–5; Reddit build Dec 6–8 untouched in the mornings; Zyrelyx build concentrated Dec 5 (evening) – Dec 7 morning; **submit Dec 7 before 11:00 WITA** (hard deadline 13:00 WITA).
- LLM: **Gemini API key (NEW format, prefix `AQ.` — Google AI Studio keys issued since ~May 2026; old format was `AIza`) supplied by him and VERIFIED WORKING 2026-12-01** (models list OK; gemini-2.5-flash / gemini-flash-latest available). Key value is NOT stored in any file/memory — at deploy time it goes straight into the server env (`LLM_API_KEY`) via the deploy dashboard / a fresh supply from him. Free-tier default model for the demo: gemini-2.5-flash.

## PLATFORM GATE — VERIFIED CLEAR 2026-12-02 15:11 WITA
Full re-read of the live hackathon pages as the signed-in participant (real URL: https://zyrelyx-global-ai-hackathon.devpost.com/, ID 32231, 274 participants): the sentence "must build using the Zyrelyx platform" appears NOWHERE in the current Rules/Overview/Resources/form; the word "platform" does not appear on Overview/Rules at all. Current Rules (5 bullets) expressly allow existing open-source libraries, frameworks, public APIs, pre-trained foundation models and starter templates with credit/disclosure; Resources prescribe free stack choice (Next.js/React/Python/FastAPI/LangGraph; deploy on Vercel/Railway/Render/Fly/AWS/GCP/HF Spaces). The only "Zyrelyx" product on the web is zyrelyx.com, a creator-commerce app (link-in-bio/storefront, 10% fee) with NO AI dev platform, API or SDK — and the hackathon never links to it. CONCLUSION: standalone PatchPilot (FastAPI + Render) complies with every participant-visible rule. Note: the browser's first-load text layer briefly surfaced an older page version (generic rules template + $7.5k/$4.5k/$2k/$1k split) — the earlier "platform clause" sighting on Dec 1 likely came from that stale version; rendered pages govern. Organizer contact: zyrelyx@gmail.com (confirmation email optional, NOT sent — needs his approval).
Deadline CONFIRMED as shown to logged-in participant: Dec 7, 2026 13:00 WITA (GMT+8) on Overview/My projects/form/schedule alike. Judging Dec 8 11:30 – Dec 12 19:30 WITA; winners Dec 13 11:30 WITA. Form: name ≤60 chars, pitch ≤200 chars, thumbnail 3:2 ≤5MB, About (markdown), Built with ≤25, Try-it-out links, gallery ≤15 imgs, video demo link (required; 2–4 min, public/unlisted), Upload a File REQUIRED (zip/pdf/word/apk ≤35MB), accept terms, submit. Prize display still unsettled: rendered Overview says only "$15,000 in prizes / 1 winner", no breakdown.
