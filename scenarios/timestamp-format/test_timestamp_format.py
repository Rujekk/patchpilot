"""Tests for the timestamp-format incident."""
import importlib.util
import json
from pathlib import Path

HERE = Path(__file__).resolve().parent
_spec = importlib.util.spec_from_file_location(
    "consumer_timestamp_format", HERE / "consumer.py")
_mod = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(_mod)
handle_event = _mod.handle_event


def _load(name: str) -> dict:
    return json.loads((HERE / name).read_text())


def test_old_payload():
    result = handle_event(_load("payload_old.json"))
    assert result["status"] == "processed"
    assert result["created_at"].startswith("2026-12-05T07:00:00")


def test_new_payload():
    result = handle_event(_load("payload_new.json"))
    assert result["status"] == "processed"
    assert result["created_at"].startswith("2026-12-05T07:00:00")
