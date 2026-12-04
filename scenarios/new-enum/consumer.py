"""Consumer: payment status mapper (BROKEN by new provider enum value).

The provider added status `partially_refunded`. This strict mapping
raises KeyError on the new value instead of handling it.
"""

STATUS_LABELS = {
    "paid": "Paid in full",
    "refunded": "Refunded in full",
}


def handle_payment_webhook(payload: dict) -> dict:
    label = STATUS_LABELS[payload["status"]]  # <-- new enum value crashes
    return {"status": "processed", "label": label,
            "amount": payload["total_amount"]}
