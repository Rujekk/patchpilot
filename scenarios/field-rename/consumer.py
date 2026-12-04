"""Consumer: payment webhook handler (BROKEN by provider field rename).

The provider renamed `amount_total` -> `total_amount`. This handler still
reads the old name and crashes with KeyError on every new webhook.
"""


def handle_payment_webhook(payload: dict) -> dict:
    amount = payload["amount_total"]  # <-- provider renamed this field
    currency = payload["currency"]
    return {"status": "processed", "amount": amount, "currency": currency}
