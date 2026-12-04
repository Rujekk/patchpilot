"""Consumer: event handler (BROKEN by provider timestamp format change).

The provider now sends `created_at` as epoch seconds (int) instead of an
ISO-8601 string. This parser still calls datetime.fromisoformat on it and
throws TypeError on every new event.
"""
from datetime import datetime, timezone


def handle_event(payload: dict) -> dict:
    created = datetime.fromisoformat(payload["created_at"])  # <-- now an int
    return {"status": "processed",
            "created_at": created.astimezone(timezone.utc).isoformat(),
            "event": payload["event"]}
