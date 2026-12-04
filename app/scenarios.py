"""Bundled incident scenarios (real code, real tests).

Each scenario ships consumer code + old/new payload samples + a pytest
suite that FAILS before the patch and must PASS after it.
"""
from __future__ import annotations

SCENARIOS = {
    "field-rename": {
        "id": "field-rename",
        "title": "Field rename — payment provider renames amount_total",
        "incident": ("Payment provider renamed the webhook field "
                     "`amount_total` to `total_amount`. The consumer crashes "
                     "with KeyError on every new payment webhook."),
        "payload_diff": "amount_total (old) -> total_amount (new)",
    },
    "timestamp-format": {
        "id": "timestamp-format",
        "title": "Timestamp format change — ISO-8601 becomes epoch seconds",
        "incident": ("Provider now sends `created_at` as epoch seconds "
                     "(int) instead of an ISO-8601 string. The consumer's "
                     "parser throws on every new event."),
        "payload_diff": "created_at: '2026-12-05T07:00:00Z' -> 1796454000",
    },
    "new-enum": {
        "id": "new-enum",
        "title": "New enum value — provider adds 'partially_refunded'",
        "incident": ("Provider added a new payment status "
                     "`partially_refunded`. The consumer's strict status "
                     "mapping raises KeyError on the new value."),
        "payload_diff": "status: paid|refunded -> + partially_refunded",
    },
}


def list_scenarios() -> list[dict]:
    return list(SCENARIOS.values())


def get(scenario_id: str) -> dict:
    return SCENARIOS[scenario_id]
