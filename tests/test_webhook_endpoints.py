from app.models.webhook_endpoint import WebhookEndpoint
from app.models.api_key import APIKey

from app.security.api_keys import hash_api_key
from app.security.webhook_encryption import decrypt_secret

from app.services.api_key_service import create_api_key
from datetime import datetime, timedelta, timezone


def test_create_webhook_endpoint(client, tenant, api_key, db_session):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Payment Notifications",
            "url": "https://example.com/webhooks/payments",
        },
    )

    # 1. Check HTTP response.
    assert response.status_code == 201

    data = response.json()

    # 2. Check response fields.
    assert data["id"] is not None
    assert data["name"] == "Payment Notifications"
    assert data["url"] == "https://example.com/webhooks/payments"
    assert data["is_active"] is True
    assert data["created_at"] is not None

    # 3. Check that a signing secret was returned.
    assert data["signing_secret"]
    assert len(data["signing_secret"]) > 0

    # 4. Check that the endpoint was saved in PostgreSQL.
    endpoint = db_session.query(WebhookEndpoint).filter_by(
        id=data["id"]
    ).first()

    assert endpoint is not None
    assert endpoint.tenant_id == tenant.id

    # 5. Check that the database contains ciphertext.
    assert endpoint.secret_encrypted.startswith("gAAAA")

    # 6. Ensure ciphertext is not exposed in the response.
    assert "secret_encrypted" not in data


def test_create_webhook_endpoint_without_api_key(client):

    response = client.post(
        "/api/v1/endpoints",
        json={
            "name": "Unauthorized Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 401


def test_create_webhook_endpoint_with_invalid_url(client, api_key):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Invalid Endpoint",
            "url": "not-a-valid-url",
        },
    )

    assert response.status_code == 422


def test_create_webhook_endpoint_with_empty_name(client, api_key):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 422


def test_webhook_secret_is_encrypted_and_decryptable(
    client,
    api_key,
    db_session,
):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Payment Notifications",
            "url": "https://example.com/webhooks/payments",
        },
    )

    assert response.status_code == 201

    data = response.json()

    endpoint = db_session.query(WebhookEndpoint).filter_by(
        id=data["id"]
    ).first()

    assert endpoint is not None

    # Database must not store plaintext.
    assert endpoint.secret_encrypted != data["signing_secret"]

    # Encrypted value must be decryptable.
    decrypted_secret = decrypt_secret(endpoint.secret_encrypted)

    # Decrypted value must match the original secret.
    assert decrypted_secret == data["signing_secret"]



def test_creation_response_never_exposes_encrypted_secret(
    client,
    api_key,
    db_session,
):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Order Notifications",
            "url": "https://example.com/webhooks/orders",
        },
    )

    assert response.status_code == 201

    data = response.json()

    # Plaintext signing secret is returned on creation.
    assert "signing_secret" in data

    # Internal database fields must never be exposed.
    assert "secret_encrypted" not in data
    assert "tenant_id" not in data
    assert "updated_at" not in data


def test_endpoint_ownership_comes_from_authenticated_tenant(
    client,
    api_key,
    tenant,
    second_tenant,
    db_session,
):

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Tenant A Endpoint",
            "url": "https://example.com/webhooks",
            "tenant_id": second_tenant.id,
        },
    )

    assert response.status_code == 201

    data = response.json()

    endpoint = db_session.query(WebhookEndpoint).filter_by(
        id=data["id"]
    ).first()

    assert endpoint is not None

    # Ownership must belong to authenticated Tenant A.
    assert endpoint.tenant_id == tenant.id

    # It must NOT belong to Tenant B.
    assert endpoint.tenant_id != second_tenant.id


def test_create_webhook_endpoint_with_inactive_api_key(
    client,
    api_key,
    db_session,
):

    # Find the API key associated with this test.
    from app.security.api_keys import hash_api_key

    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    # Deactivate the API key.
    api_key_record.is_active = False
    db_session.flush()

    # Try creating an endpoint using the inactive key.
    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Inactive Key Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 401


def test_create_webhook_endpoint_with_expired_api_key(
    client,
    api_key,
    db_session,
):

    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    # Set expiry time in the past.
    api_key_record.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )

    db_session.flush()

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Expired Key Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 401


def test_inactive_api_key_does_not_create_endpoint(
    client,
    api_key,
    db_session,
):

    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    api_key_record.is_active = False
    db_session.flush()

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Should Not Exist",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 401

    # Verify that no endpoint was created.
    endpoint = db_session.query(WebhookEndpoint).filter_by(
        name="Should Not Exist"
    ).first()

    assert endpoint is None


def test_retrieve_own_webhook_endpoint(
    client,
    api_key,
):

    # First, create an endpoint.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Payment Notifications",
            "url": "https://example.com/webhooks/payments",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # Now retrieve that endpoint.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
        headers={
            "X-API-Key": api_key,
        },
    )

    assert response.status_code == 200

    data = response.json()

    assert data["id"] == endpoint_id
    assert data["name"] == "Payment Notifications"
    assert data["url"] == "https://example.com/webhooks/payments"
    assert data["is_active"] is True

    # Sensitive fields must never be returned.
    assert "signing_secret" not in data
    assert "secret_encrypted" not in data
    assert "tenant_id" not in data

def test_tenant_cannot_retrieve_another_tenants_endpoint(
    client,
    api_key,
    second_api_key,
):

    # Tenant A creates an endpoint.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Tenant A Payments",
            "url": "https://example.com/webhooks/payments",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # Tenant B tries to retrieve Tenant A's endpoint.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
        headers={
            "X-API-Key": second_api_key,
        },
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Webhook endpoint not found"


def test_retrieve_nonexistent_webhook_endpoint(
    client,
    api_key,
):

    response = client.get(
        "/api/v1/endpoints/999999",
        headers={
            "X-API-Key": api_key,
        },
    )

    assert response.status_code == 404

    assert response.json()["detail"] == "Webhook endpoint not found"


def test_retrieve_webhook_endpoint_without_api_key(
    client,
    api_key,
):

    # First create an endpoint using valid authentication.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Private Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # Try retrieving it without an API key.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
    )

    assert response.status_code == 401


def test_retrieve_endpoint_with_inactive_api_key(
    client,
    api_key,
    db_session,
):

    # Create endpoint using a valid API key.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Private Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # Find and deactivate the API key.
    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    api_key_record.is_active = False
    db_session.flush()

    # Try retrieving with the revoked key.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
        headers={
            "X-API-Key": api_key,
        },
    )

    assert response.status_code == 401

def test_retrieve_endpoint_with_expired_api_key(
    client,
    api_key,
    db_session,
):

    # Create endpoint using a valid API key.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Private Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # Find the API key.
    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    # Expire the key.
    api_key_record.expires_at = (
        datetime.now(timezone.utc) - timedelta(days=1)
    )

    db_session.flush()

    # Attempt retrieval using the expired key.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
        headers={
            "X-API-Key": api_key,
        },
    )

    assert response.status_code == 401



def test_suspended_tenant_cannot_create_endpoint(
    client,
    api_key,
    tenant,
    db_session,
):
    tenant.is_suspended = True
    db_session.flush()

    response = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Suspended Tenant Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 403

    assert response.json()["detail"] == (
        "Tenant account is suspended"
    )

    endpoint = db_session.query(WebhookEndpoint).filter_by(
        tenant_id=tenant.id,
        name="Suspended Tenant Endpoint",
    ).first()

    assert endpoint is None




def test_suspended_tenant_cannot_retrieve_endpoint(
    client,
    api_key,
    tenant,
    db_session,
):
    # 1. Create an endpoint while tenant is active.
    create_response = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Existing Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert create_response.status_code == 201

    endpoint_id = create_response.json()["id"]

    # 2. Suspend the tenant.
    tenant.is_suspended = True
    db_session.flush()

    # 3. Try retrieving the existing endpoint.
    response = client.get(
        f"/api/v1/endpoints/{endpoint_id}",
        headers={"X-API-Key": api_key},
    )

    # 4. Verify access is rejected.
    assert response.status_code == 403

    assert response.json()["detail"] == (
        "Tenant account is suspended"
    )



def test_all_api_keys_of_suspended_tenant_are_blocked(
    client,
    api_key,
    tenant,
    db_session,
):
    # Create a second API key for the same tenant.
    second_key_record, second_raw_key = create_api_key(
        db=db_session,
        tenant_id=tenant.id,
        name="Second Test API Key",
    )

    # Suspend the tenant.
    tenant.is_suspended = True
    db_session.flush()

    # Try accessing the endpoint with both API keys.
    for raw_key in [api_key, second_raw_key]:
        response = client.post(
            "/api/v1/endpoints",
            headers={"X-API-Key": raw_key},
            json={
                "name": "Blocked Endpoint",
                "url": "https://example.com/webhooks",
            },
        )

        assert response.status_code == 403
        assert response.json()["detail"] == (
            "Tenant account is suspended"
        )



def test_active_tenant_can_create_endpoint(
    client,
    api_key,
    tenant,
):
    assert tenant.is_suspended is False

    response = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Active Tenant Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 201
    assert response.json()["name"] == "Active Tenant Endpoint"




def test_suspending_one_tenant_does_not_affect_another(
    client,
    api_key,
    tenant,
    second_api_key,
    second_tenant,
):
    # Suspend Company A.
    tenant.is_suspended = True

    # Company B remains active.
    assert second_tenant.is_suspended is False

    # Company A must be blocked.
    response_a = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Company A Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response_a.status_code == 403

    # Company B must still have access.
    response_b = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": second_api_key},
        json={
            "name": "Company B Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response_b.status_code == 201
    assert response_b.json()["name"] == "Company B Endpoint"



def test_unsuspended_tenant_can_access_webhookhub_again(
    client,
    api_key,
    tenant,
    db_session,
):
    # Suspend tenant.
    tenant.is_suspended = True
    db_session.flush()

    blocked_response = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Restored Tenant Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert blocked_response.status_code == 403

    # Administrator restores tenant.
    tenant.is_suspended = False
    db_session.flush()

    restored_response = client.post(
        "/api/v1/endpoints",
        headers={"X-API-Key": api_key},
        json={
            "name": "Restored Tenant Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert restored_response.status_code == 201
    assert restored_response.json()["name"] == (
        "Restored Tenant Endpoint"
    )


def test_create_webhook_endpoint_with_future_expiring_api_key(
    client,
    api_key,
    db_session,
):
    api_key_record = db_session.query(APIKey).filter_by(
        key_hash=hash_api_key(api_key)
    ).first()

    assert api_key_record is not None

    # Set expiry time in the future.
    api_key_record.expires_at = (
        datetime.now(timezone.utc) + timedelta(days=1)
    )

    db_session.flush()

    response = client.post(
        "/api/v1/endpoints",
        headers={
            "X-API-Key": api_key,
        },
        json={
            "name": "Future Expiring Key Endpoint",
            "url": "https://example.com/webhooks",
        },
    )

    assert response.status_code == 201
