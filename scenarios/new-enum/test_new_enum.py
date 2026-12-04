"""Tests for the new-enum incident."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "consumer_new_enum", HERE / "consumer.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
handle_payment_webhook = _mod.handle_payment_webhook


def _load(name: str) -> dict:
    return json.loads((HERE / name).read_text())


def test_old_payload():
    result = handle_payment_webhook(_load("payload_old.json"))
    assert result["label"] == "Paid in full"


def test_new_payload():
    result = handle_payment_webhook(_load("payload_new.json"))
    assert result["status"] == "processed"
    assert result["label"]  # any non-empty human label is acceptable
    assert result["amount"] == 2500
