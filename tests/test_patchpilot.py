"""Tests for PatchPilot mechanics.

The LLM is mocked at the HTTP transport level (no network, no key): the
mock returns a fixed diagnosis + a correct patch. This verifies the
pipeline, sandbox and verifier — the real Gemini call is exercised only
in Live demo with the server key.
"""
import json
import sys
from pathlib import Path

import httpx
import pytest
from fastapi.testclient import TestClient

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

from app import llm, pipeline, scenarios  # noqa: E402
from app.main import app  # noqa: E402

FIXED_PLAN = json.dumps({
    "classification": "provider breaking change",
    "root_cause": "field renamed by provider",
    "plan": ["reproduce", "patch consumer", "run tests"],
    "confidence": 0.9,
})

FIXED_PATCHES = {
    "field-rename": '''"""Consumer: payment webhook handler (patched)."""


def handle_payment_webhook(payload: dict) -> dict:
    amount = payload.get("total_amount", payload.get("amount_total"))
    currency = payload["currency"]
    return {"status": "processed", "amount": amount, "currency": currency}
''',
    "timestamp-format": '''"""Consumer: event handler (patched)."""
from datetime import datetime, timezone


def handle_event(payload: dict) -> dict:
    raw = payload["created_at"]
    if isinstance(raw, (int, float)):
        created = datetime.fromtimestamp(raw, tz=timezone.utc)
    else:
        created = datetime.fromisoformat(raw.replace("Z", "+00:00"))
    return {"status": "processed",
            "created_at": created.astimezone(timezone.utc).isoformat(),
            "event": payload["event"]}
''',
    "new-enum": '''"""Consumer: payment status mapper (patched)."""

STATUS_LABELS = {
    "paid": "Paid in full",
    "refunded": "Refunded in full",
    "partially_refunded": "Partially refunded",
}


def handle_payment_webhook(payload: dict) -> dict:
    label = STATUS_LABELS[payload["status"]]
    return {"status": "processed", "label": label,
            "amount": payload["total_amount"]}
''',
}


class MockLLM(llm.GeminiClient):
    """Deterministic stand-in used ONLY by tests, never by the demo."""

    def __init__(self, scenario_id: str):
        super().__init__(api_key="test-key")
        self.scenario_id = scenario_id
        self.calls = 0

    def generate(self, prompt: str, timeout: int = 60):
        self.calls += 1
        if "Planner/Diagnostician" in prompt:
            return FIXED_PLAN, 42
        return FIXED_PATCHES[self.scenario_id], 84


@pytest.mark.parametrize("scenario_id", ["field-rename", "timestamp-format",
                                        "new-enum"])
def test_scenario_fails_before_patch_and_passes_after(scenario_id):
    run = pipeline.execute_run(scenario_id, "127.0.0.1",
                               llm_client=MockLLM(scenario_id))
    assert run.state == "SHIPPED", run.brief
    assert run.verdict == "PASS"
    assert run.confidence == 0.9
    assert "FAIL" in run.test_before
    assert run.diff.strip() != ""
    assert len(run.steps) >= 4


def test_reproduce_failure_is_real():
    """The sandbox pytest genuinely fails on the unpatched consumer."""
    import shutil
    import tempfile
    workdir = Path(tempfile.mkdtemp())
    shutil.copytree(pipeline.SCENARIOS_DIR / "field-rename", workdir,
                    dirs_exist_ok=True)
    passed, out = pipeline._run_pytest(workdir)
    assert not passed
    assert "KeyError" in out or "FAILED" in out
    shutil.rmtree(workdir, ignore_errors=True)


def test_patch_safety_blocks_dangerous_imports():
    assert pipeline._check_patch_safety("import os\nx = 1") is not None
    assert pipeline._check_patch_safety("import subprocess") is not None
    assert pipeline._check_patch_safety("x = eval('1')") is not None
    assert pipeline._check_patch_safety("def f(p):\n    return p['a']") is None


def test_low_confidence_escalates_without_patch():
    class LowConf(MockLLM):
        def generate(self, prompt, timeout=60):
            if "Planner/Diagnostician" in prompt:
                return json.dumps({"classification": "?", "root_cause": "?",
                                   "plan": [], "confidence": 0.3}), 10
            return FIXED_PATCHES[self.scenario_id], 10

    run = pipeline.execute_run("field-rename", "127.0.0.1",
                               llm_client=LowConf("field-rename"))
    assert run.state == "ESCALATED"
    assert run.diff == ""


def test_no_key_means_no_run():
    run = pipeline.execute_run("field-rename", "127.0.0.1", llm_client=None)
    assert run.state == "ESCALATED"
    assert "never simulates" in run.brief


def test_gemini_client_parses_response():
    def handler(request: httpx.Request) -> httpx.Response:
        return httpx.Response(200, json={
            "candidates": [{"content": {"parts": [{"text": "hello"}]}}],
            "usageMetadata": {"totalTokenCount": 7}})
    client = llm.GeminiClient(
        api_key="k", transport=httpx.MockTransport(handler))
    text, tokens = client.generate("hi")
    assert text == "hello" and tokens == 7


def test_api_health_and_scenarios():
    client = TestClient(app)
    assert client.get("/health").status_code == 200
    data = client.get("/scenarios").json()
    assert len(data["scenarios"]) == 3


def test_api_run_without_key_is_honest_503(monkeypatch):
    monkeypatch.delenv("LLM_API_KEY", raising=False)
    client = TestClient(app)
    resp = client.post("/runs", json={"scenario_id": "field-rename"})
    assert resp.status_code == 503
