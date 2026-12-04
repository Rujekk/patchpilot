"""PatchPilot API — FastAPI backend + single-page dashboard.

Endpoints:
  GET  /health            — liveness + whether Live mode is configured
  GET  /scenarios         — bundled incident scenarios
  POST /runs              — start a Live healing run (rate-limited 5/h/IP)
  GET  /runs/{run_id}     — audit-trail report (JSON)
  GET  /runs/{run_id}/events — SSE replay of the run timeline
  GET  /                   — dashboard (Diff & Verification Proof panel)
"""
from __future__ import annotations

import json
import os
import time
from pathlib import Path

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel

from . import llm, pipeline, scenarios

app = FastAPI(title="PatchPilot",
              description="Autonomous API & Webhook Incident Self-Healer")
STATIC_DIR = Path(__file__).resolve().parent / "static"


class RunRequest(BaseModel):
    scenario_id: str


def _client_ip(request: Request) -> str:
    forwarded = request.headers.get("x-forwarded-for")
    if forwarded:
        return forwarded.split(",")[0].strip()
    return request.client.host if request.client else "unknown"


@app.get("/health")
def health() -> dict:
    return {"status": "ok",
            "live_configured": llm.GeminiClient().configured,
            "live_runs_per_hour_per_ip": pipeline.LIVE_RUNS_PER_HOUR}


@app.get("/scenarios")
def list_scenarios() -> dict:
    return {"scenarios": scenarios.list_scenarios()}


@app.post("/runs")
def start_run(body: RunRequest, request: Request) -> dict:
    """Start a Live healing run (synchronous: blocks until SHIPPED or
    ESCALATED, so the demo shows the real pipeline end-to-end)."""
    if body.scenario_id not in scenarios.SCENARIOS:
        raise HTTPException(404, f"unknown scenario: {body.scenario_id}")
    client = llm.GeminiClient()
    if not client.configured:
        raise HTTPException(
            503, "Live mode disabled: no LLM_API_KEY configured on the "
                 "server. PatchPilot never simulates LLM output.")
    ip = _client_ip(request)
    allowed, used = pipeline.check_live_quota(ip)
    if not allowed:
        raise HTTPException(
            429, f"Live rate limit reached: {used}/"
                 f"{pipeline.LIVE_RUNS_PER_HOUR} runs in the last hour.")
    pipeline._record_live_use(ip)
    run = pipeline.execute_run(body.scenario_id, ip, llm_client=client)
    pipeline.save_report(run, ip)
    return {"run_id": run.run_id, "scenario_id": run.scenario_id,
            "state": run.state, "verdict": run.verdict,
            "confidence": run.confidence, "brief": run.brief,
            "diff": run.diff, "test_before": run.test_before,
            "test_after": run.test_after,
            "steps": [s.__dict__ for s in run.steps]}


@app.get("/runs/{run_id}")
def get_run(run_id: str) -> dict:
    report = pipeline.load_report(run_id)
    if report is None:
        raise HTTPException(404, f"unknown run: {run_id}")
    return report


@app.get("/runs/{run_id}/events")
def run_events(run_id: str):
    def stream():
        deadline = time.time() + 180
        while time.time() < deadline:
            report = pipeline.load_report(run_id)
            if report:
                yield f"data: {json.dumps(report)}\n\n"
                return
            time.sleep(1)
        yield "data: {\"error\": \"run not found or timed out\"}\n\n"
    return StreamingResponse(stream(), media_type="text/event-stream")


@app.get("/", response_class=HTMLResponse)
def dashboard() -> str:
    return (STATIC_DIR / "index.html").read_text()
