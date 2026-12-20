import hmac, hashlib, time

def generate_signature(
    secret: str,
    timestamp: str,
    delivery_id: str,
    payload: bytes,
) -> str:

    message = (
        timestamp.encode("utf-8")
        + b"."
        + delivery_id.encode("utf-8")
        + b"."
        + payload
    )

    signature = hmac.new(
        secret.encode("utf-8"),
        message,
        hashlib.sha256,
    ).hexdigest()

    return f"v1={signature}"


def verify_signature(
    secret: str,
    timestamp: str,
    delivery_id: str,
    payload: bytes,
    received_signature: str,
) -> bool:

    expected_signature = generate_signature(
        secret=secret,
        timestamp=timestamp,
        delivery_id=delivery_id,
        payload=payload,
    )

    return hmac.compare_digest(
        expected_signature,
        received_signature,
    )

def is_timestamp_fresh(
    timestamp: str,
    tolerance_seconds: int = 300,
    current_time: int | None = None,
) -> bool:

    try:
        request_time = int(timestamp)
    except (TypeError, ValueError):
        return False

    now = int(time.time()) if current_time is None else current_time

    if request_time > now + tolerance_seconds:
        return False

    if now - request_time > tolerance_seconds:
        return False

    return True

