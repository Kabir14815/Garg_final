"""Notify every customer when metal rates change."""
from __future__ import annotations

import threading
from typing import Any

RATE_KEYS = ("gold_24k", "gold_22k", "silver", "diamond", "bronze")


def rates_materially_changed(before: dict, after: dict) -> bool:
    for key in RATE_KEYS:
        old = round(float(before.get(key) or 0), 2)
        new = round(float(after.get(key) or 0), 2)
        if old != new:
            return True
    return False


def _inr(amount: float) -> str:
    n = int(round(float(amount or 0)))
    sign = "-" if n < 0 else ""
    digits = str(abs(n))
    if len(digits) <= 3:
        return f"{sign}₹{digits}"
    head, tail = digits[:-3], digits[-3:]
    groups = [tail]
    while head:
        groups.append(head[-2:])
        head = head[:-2]
    return sign + "₹" + ",".join(reversed(groups))


def _body(rates: dict) -> str:
    return (
        f"24K {_inr(rates.get('gold_24k', 0))}/g · "
        f"22K {_inr(rates.get('gold_22k', 0))}/g · "
        f"Silver {_inr(rates.get('silver', 0))}/g"
    )


def notify_metal_rates_updated(rates: dict[str, Any]) -> None:
    """Fan out an inbox row and a push. Runs off the request thread."""
    snapshot = {key: rates.get(key, 0) for key in RATE_KEYS}
    threading.Thread(
        target=_deliver,
        args=(snapshot,),
        daemon=True,
        name="metal-rate-alert",
    ).start()


def _deliver(rates: dict) -> None:
    title = "Metal rates updated"
    body = _body(rates)
    data = {
        "type": "rates",
        "product_id": "",
        "click_action": "FLUTTER_NOTIFICATION_CLICK",
    }
    try:
        from app.notification_store import fanout_broadcast_notification, log_send, tokens_for_audience
        from app.fcm import init_firebase, is_ready, send_to_tokens, send_to_topic, status_message

        try:
            fanout_broadcast_notification(
                title=title,
                body=body,
                audience="all",
                data=data,
            )
        except Exception as exc:
            print(f"⚠ Rate-update inbox fanout failed: {exc}")

        if not init_firebase() or not is_ready():
            log_send(
                title=title,
                body=body,
                audience="all",
                image_url=None,
                data=data,
                sent_by="system",
                fcm_message_id=None,
                error=status_message(),
            )
            print(f"⚠ Rate-update push skipped: {status_message()}")
            return

        message_id = send_to_topic(
            title=title,
            body=body,
            audience="all",
            data=data,
        )
        tokens = tokens_for_audience("all")
        if tokens:
            send_to_tokens(
                tokens=tokens,
                title=title,
                body=body,
                data=data,
            )
        log_send(
            title=title,
            body=body,
            audience="all",
            image_url=None,
            data=data,
            sent_by="system",
            fcm_message_id=message_id,
        )
    except Exception as exc:
        print(f"⚠ Rate-update notification failed: {exc}")
        try:
            from app.notification_store import log_send

            log_send(
                title=title,
                body=body,
                audience="all",
                image_url=None,
                data=data,
                sent_by="system",
                fcm_message_id=None,
                error=str(exc),
            )
        except Exception:
            pass
