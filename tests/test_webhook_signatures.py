from app.security.webhook_signatures import (
    generate_signature,
    verify_signature,
)


def test_valid_signature():

    secret = "fake_test_secret_123"
    timestamp = "1797500000"
    delivery_id = "del_101"
    payload = b'{"event":"payment.success"}'

    signature = generate_signature(
        secret,
        timestamp,
        delivery_id,
        payload,
    )

    result = verify_signature(
        secret,
        timestamp,
        delivery_id,
        payload,
        signature,
    )

    assert result is True


def test_modified_payload():

    secret = "fake_test_secret_123"
    timestamp = "1797500000"
    delivery_id = "del_101"

    original_payload = b'{"event":"payment.success"}'
    modified_payload = b'{"event":"payment.failed"}'

    signature = generate_signature(
        secret,
        timestamp,
        delivery_id,
        original_payload,
    )

    result = verify_signature(
        secret,
        timestamp,
        delivery_id,
        modified_payload,
        signature,
    )

    assert result is False


def test_wrong_secret():

    sender_secret = "fake_test_secret_123"
    timestamp = "1797500000"
    delivery_id = "del_101"
    payload = b'{"event":"payment.success"}'

    receiver_secret = "fake_test_secret_456"
    
    signature = generate_signature(
        sender_secret,
        timestamp,
        delivery_id,
        payload,
    )
    
    result = verify_signature(
        receiver_secret,
        timestamp,
        delivery_id,
        payload,
        signature,
    )
    
    assert result is False

def test_modified_timestamp():

    secret = "fake_test_secret_123"
    original_timestamp = "1797500000"
    delivery_id = "del_101"
    payload = b'{"event":"payment.success"}'

    modified_timestamp = "2797500000"

    signature = generate_signature(
        secret,
        original_timestamp,
        delivery_id,
        payload,
    )
    
    result = verify_signature(
        secret,
        modified_timestamp,
        delivery_id,
        payload,
        signature,
    )
    
    assert result is False



def test_modified_delivery_id():

    secret = "fake_test_secret_123"
    timestamp = "1797500000"
    original_delivery_id = "del_101"
    payload = b'{"event":"payment.success"}'

    modified_delivery_id = "del_102"
    
    signature = generate_signature(
        secret,
        timestamp,
        original_delivery_id,
        payload,
    )
    
    result = verify_signature(
        secret,
        timestamp,
        modified_delivery_id,
        payload,
        signature,
    )
    
    assert result is False



from app.security.webhook_signatures import is_timestamp_fresh


def test_fresh_timestamp():
    result = is_timestamp_fresh(
        timestamp="1800000000",
        current_time=1800000100,
    )

    assert result is True


def test_expired_timestamp():
    result = is_timestamp_fresh(
        timestamp="1800000000",
        current_time=1800000400,
    )

    assert result is False


def test_future_timestamp():
    result = is_timestamp_fresh(
        timestamp="1800000400",
        current_time=1800000000,
    )

    assert result is False


def test_invalid_timestamp():
    result = is_timestamp_fresh(
        timestamp="not-a-timestamp",
        current_time=1800000000,
    )

    assert result is False


def test_valid_request_passes_both_checks():

    secret = "fake_test_secret_123"
    timestamp = "1800000000"
    delivery_id = "del_101"
    payload = b'{"event":"payment.success"}'

    signature = generate_signature(
        secret,
        timestamp,
        delivery_id,
        payload,
    )

    timestamp_valid = is_timestamp_fresh(
        timestamp,
        current_time=1800000100,
    )

    signature_valid = verify_signature(
        secret,
        timestamp,
        delivery_id,
        payload,
        signature,
    )

    assert timestamp_valid is True
    assert signature_valid is True


def test_timestamp_tolerance_boundaries():
    current_time = 1800000000

    # Exactly 300 seconds in the past: accepted.
    assert is_timestamp_fresh(
        str(current_time - 300),
        current_time=current_time,
    ) is True

    # 301 seconds in the past: rejected.
    assert is_timestamp_fresh(
        str(current_time - 301),
        current_time=current_time,
    ) is False

    # Exactly 300 seconds in the future: accepted.
    assert is_timestamp_fresh(
        str(current_time + 300),
        current_time=current_time,
    ) is True

    # 301 seconds in the future: rejected.
    assert is_timestamp_fresh(
        str(current_time + 301),
        current_time=current_time,
    ) is False
