"""Tests for the field-rename incident.

test_old_payload passes on the broken code (backwards compat);
test_new_payload FAILS before the patch and must PASS after it.
"""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "consumer_field_rename", HERE / "consumer.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
handle_payment_webhook = _mod.handle_payment_webhook


def _load(name: str) -> dict:
    return json.loads((HERE / name).read_text())


def test_old_payload():
    result = handle_payment_webhook(_load("payload_old.json"))
    assert result["status"] == "processed"
    assert result["amount"] == 4999
    assert result["currency"] == "USD"


def test_new_payload():
    result = handle_payment_webhook(_load("payload_new.json"))
    assert result["status"] == "processed"
    assert result["amount"] == 4999
    assert result["currency"] == "USD"
