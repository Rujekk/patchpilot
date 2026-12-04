"""PatchPilot — Autonomous API & Webhook Incident Self-Healer (lean build).

Pipeline (explicit state machine):
  INTAKE -> PLANNING -> EXECUTING -> VERIFYING -> (SELF_HEAL retry <=2)
  -> SHIPPED | ESCALATED

Rules enforced here (see ARCHITECTURE.md):
- Live mode calls a REAL LLM (Gemini, key from env LLM_API_KEY only).
  Without a key Live is honestly disabled; there is no canned-output mode.
- The reproduce -> patch -> test-verify loop always executes for real:
  pytest genuinely runs in a throwaway sandbox copy, before and after patch.
- Rate limit: 5 Live runs / hour / IP (SQLite, server-side).
"""
from __future__ import annotations

import difflib
import hashlib
import json
import os
import re
import shutil
import sqlite3
import subprocess
import sys
import tempfile
import time
import uuid
from dataclasses import dataclass, field
from pathlib import Path

from . import llm, scenarios

BASE_DIR = Path(__file__).resolve().parent.parent
SCENARIOS_DIR = BASE_DIR / "scenarios"
DATA_DIR = BASE_DIR / "data"
DATA_DIR.mkdir(exist_ok=True)
DB_PATH = DATA_DIR / "patchpilot.sqlite3"

MAX_SELF_HEAL_RETRIES = 2
CONFIDENCE_THRESHOLD = 0.6
LIVE_RUNS_PER_HOUR = 5

# Imports a patch may never introduce (scope-creep / sandbox-escape guard).
BLOCKED_IMPORTS = ("os", "sys", "subprocess", "socket", "urllib", "requests",
                   "httpx", "pathlib", "shutil", "eval", "exec", "open")


@dataclass
class Step:
    agent: str
    tool: str
    detail: str
    latency_ms: int = 0
    tokens: int = 0
    status: str = "done"


@dataclass
class Run:
    run_id: str
    scenario_id: str
    state: str = "INTAKE"
    confidence: float | None = None
    steps: list = field(default_factory=list)
    diff: str = ""
    test_before: str = ""
    test_after: str = ""
    verdict: str = ""
    brief: str = ""
    error: str = ""


def _db() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.execute(
        "CREATE TABLE IF NOT EXISTS runs "
        "(run_id TEXT PRIMARY KEY, scenario_id TEXT, state TEXT, "
        " client_ip TEXT, created_at REAL, report TEXT)")
    conn.execute(
        "CREATE TABLE IF NOT EXISTS live_quota "
        "(client_ip TEXT, ts REAL)")
    conn.commit()
    return conn


def check_live_quota(client_ip: str) -> tuple[bool, int]:
    """Return (allowed, runs_used_in_last_hour)."""
    now = time.time()
    conn = _db()
    try:
        conn.execute("DELETE FROM live_quota WHERE ts < ?", (now - 3600,))
        used = conn.execute(
            "SELECT COUNT(*) FROM live_quota WHERE client_ip = ?",
            (client_ip,)).fetchone()[0]
        return used < LIVE_RUNS_PER_HOUR, used
    finally:
        conn.close()


def _record_live_use(client_ip: str) -> None:
    conn = _db()
    try:
        conn.execute("INSERT INTO live_quota VALUES (?, ?)",
                     (client_ip, time.time()))
        conn.commit()
    finally:
        conn.close()


def save_report(run: Run, client_ip: str) -> None:
    report = {
        "run_id": run.run_id, "scenario_id": run.scenario_id,
        "state": run.state, "confidence": run.confidence,
        "verdict": run.verdict, "brief": run.brief, "error": run.error,
        "diff": run.diff, "test_before": run.test_before,
        "test_after": run.test_after,
        "steps": [s.__dict__ for s in run.steps],
    }
    conn = _db()
    try:
        conn.execute(
            "INSERT OR REPLACE INTO runs VALUES (?,?,?,?,?,?)",
            (run.run_id, run.scenario_id, run.state, client_ip,
             time.time(), json.dumps(report)))
        conn.commit()
    finally:
        conn.close()


def load_report(run_id: str) -> dict | None:
    conn = _db()
    try:
        row = conn.execute("SELECT report FROM runs WHERE run_id = ?",
                           (run_id,)).fetchone()
        return json.loads(row[0]) if row else None
    finally:
        conn.close()


def _hash(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()[:12]


def _run_pytest(workdir: Path, timeout: int = 60) -> tuple[bool, str]:
    """Run the scenario pytest suite for real in the sandbox copy."""
    proc = subprocess.run(
        [sys.executable, "-m", "pytest", "-q"],
        cwd=str(workdir), capture_output=True, text=True, timeout=timeout)
    out = (proc.stdout + proc.stderr)[-4000:]
    return proc.returncode == 0, out


def _check_patch_safety(patched_source: str) -> str | None:
    """Reject patches that widen scope (new imports / destructive calls)."""
    for name in BLOCKED_IMPORTS:
        if re.search(rf"^\s*(import|from)\s+{re.escape(name)}\b",
                     patched_source, re.MULTILINE):
            return f"blocked import: {name}"
        if name in ("eval", "exec", "open") and re.search(
                rf"\b{name}\s*\(", patched_source):
            return f"blocked call: {name}()"
    return None


def execute_run(scenario_id: str, client_ip: str,
                llm_client: llm.GeminiClient | None = None) -> Run:
    """Run the full pipeline synchronously; returns the finished Run."""
    run = Run(run_id=uuid.uuid4().hex[:12], scenario_id=scenario_id)
    t0 = time.time()

    def step(agent: str, tool: str, detail: str, **kw) -> None:
        run.steps.append(Step(agent=agent, tool=tool, detail=detail,
                              latency_ms=int((time.time() - t0) * 1000),
                              **kw))

    try:
        scenario = scenarios.get(scenario_id)
    except KeyError:
        run.state, run.error = "ESCALATED", f"unknown scenario: {scenario_id}"
        return run

    # --- INTAKE: copy scenario into a throwaway sandbox ---
    workdir = Path(tempfile.mkdtemp(prefix=f"patchpilot-{run.run_id}-"))
    shutil.copytree(SCENARIOS_DIR / scenario_id, workdir, dirs_exist_ok=True)
    consumer_path = workdir / "consumer.py"
    original_source = consumer_path.read_text()
    step("planner", "read_file",
         f"intake {scenario_id}: consumer.py ({len(original_source)} bytes), "
         f"payload diff {scenario['payload_diff']}")

    # --- REPRODUCE: tests must FAIL before the patch (real execution) ---
    run.state = "EXECUTING"
    passed_before, out_before = _run_pytest(workdir)
    run.test_before = out_before
    step("executor", "run_tests",
         f"reproduce: pytest before patch -> "
         f"{'PASS' if passed_before else 'FAIL'} "
         f"(hash { _hash(out_before) })")
    if passed_before:
        run.state, run.verdict = "ESCALATED", "FAIL"
        run.brief = ("Incident did not reproduce: the test suite already "
                     "passes on the unpatched consumer. Nothing to heal.")
        step("critic", "verify", run.brief)
        shutil.rmtree(workdir, ignore_errors=True)
        return run

    # --- PLANNING + PATCH: real LLM call (Live mode only) ---
    if llm_client is None:
        run.state, run.verdict = "ESCALATED", "FAIL"
        run.error = ("Live mode disabled: no LLM_API_KEY configured. "
                     "PatchPilot never simulates LLM output.")
        run.brief = run.error
        step("planner", "llm", run.error)
        shutil.rmtree(workdir, ignore_errors=True)
        return run

    run.state = "PLANNING"
    plan_prompt = (
        "You are PatchPilot's Planner/Diagnostician. An API/webhook consumer "
        "broke after a provider change. Diagnose the root cause and return "
        "STRICT JSON only: {\"classification\": str, \"root_cause\": str, "
        "\"plan\": [str, ...], \"confidence\": float 0..1}.\n\n"
        f"Scenario: {scenario['title']}\n"
        f"Incident: {scenario['incident']}\n"
        f"Consumer code:\n```python\n{original_source}\n```\n"
        f"Failing test output:\n{out_before}\n")
    plan_text, plan_tokens = llm_client.generate(plan_prompt)
    step("planner", "llm",
         f"diagnosis received ({len(plan_text)} chars)", tokens=plan_tokens)
    try:
        plan = json.loads(plan_text[plan_text.index("{"):plan_text.rindex("}") + 1])
        run.confidence = float(plan.get("confidence", 0.0))
    except (ValueError, IndexError, KeyError) as exc:
        run.state, run.verdict = "ESCALATED", "FAIL"
        run.brief = f"Planner returned unparsable output: {exc}"
        step("critic", "verify", run.brief)
        shutil.rmtree(workdir, ignore_errors=True)
        return run
    step("planner", "plan",
         f"{plan.get('classification', '?')}: {plan.get('root_cause', '?')} "
         f"(confidence {run.confidence:.2f})")
    if run.confidence is not None and run.confidence < CONFIDENCE_THRESHOLD:
        run.state, run.verdict = "ESCALATED", "FAIL"
        run.brief = (f"Confidence {run.confidence:.2f} below threshold "
                     f"{CONFIDENCE_THRESHOLD}; escalating to a human instead "
                     "of guessing a patch.")
        step("critic", "verify", run.brief)
        shutil.rmtree(workdir, ignore_errors=True)
        return run

    # --- EXECUTING: LLM drafts the patch; apply in sandbox; verify ---
    run.state = "VERIFYING"
    patched_source = None
    last_failure = out_before
    for attempt in range(1, MAX_SELF_HEAL_RETRIES + 1):
        patch_prompt = (
            "You are PatchPilot's Executor. Write the FIXED consumer.py for "
            "the incident below. Return ONLY the complete corrected Python "
            "file, no markdown fences, no explanation. Keep the same public "
            "function names and signatures; fix only the provider-change "
            "incompatibility; do not add imports.\n\n"
            f"Scenario: {scenario['title']}\nIncident: {scenario['incident']}\n"
            f"Current consumer.py:\n```python\n{original_source}\n```\n"
            f"Failing test output:\n{last_failure}\n")
        patch_text, patch_tokens = llm_client.generate(patch_prompt)
        step("executor", "llm",
             f"patch draft attempt {attempt} ({len(patch_text)} chars)",
             tokens=patch_tokens)
        patched_source = patch_text.strip()
        if patched_source.startswith("```"):
            patched_source = re.sub(r"^```[a-z]*\n?", "", patched_source)
            patched_source = re.sub(r"\n```\s*$", "", patched_source)
        safety = _check_patch_safety(patched_source)
        if safety:
            last_failure = f"patch rejected by safety check: {safety}"
            step("critic", "verify", last_failure)
            continue
        consumer_path.write_text(patched_source)
        step("executor", "apply_patch",
             f"applied patch to consumer.py in sandbox "
             f"(diff hash {_hash(patched_source)})")
        passed_after, out_after = _run_pytest(workdir)
        run.test_after = out_after
        step("critic", "run_tests",
             f"verify attempt {attempt}: pytest after patch -> "
             f"{'PASS' if passed_after else 'FAIL'}")
        if passed_after:
            run.diff = "".join(difflib.unified_diff(
                original_source.splitlines(keepends=True),
                patched_source.splitlines(keepends=True),
                fromfile="consumer.py (before)", tofile="consumer.py (after)"))
            run.state, run.verdict = "SHIPPED", "PASS"
            run.brief = (f"Incident healed in {attempt} attempt(s): "
                         f"{plan.get('root_cause', '')} "
                         f"(confidence {run.confidence:.2f}). "
                         "Patch verified by the real test suite.")
            step("critic", "verify", "verdict PASS — patch shipped")
            shutil.rmtree(workdir, ignore_errors=True)
            return run
        last_failure = out_after

    run.state, run.verdict = "ESCALATED", "FAIL"
    run.diff = "".join(difflib.unified_diff(
        original_source.splitlines(keepends=True),
        (patched_source or "").splitlines(keepends=True),
        fromfile="consumer.py (before)", tofile="consumer.py (after)"))
    run.brief = (f"Verifier failed {MAX_SELF_HEAL_RETRIES} patch attempts; "
                 "escalating with the full audit trail instead of shipping "
                 "an unverified patch.")
    step("critic", "verify", run.brief)
    shutil.rmtree(workdir, ignore_errors=True)
    return run
