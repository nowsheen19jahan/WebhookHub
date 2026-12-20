from sqlalchemy import select

from app.security.api_keys import authenticate_api_key
from app.models import APIKey, Event


def test_create_event(client, tenant, api_key, db_session):
    response = client.post(
        "/api/v1/events",
        headers={"X-API-Key": api_key},
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 101,
                "amount": 2500
            }
        }
    )
    
    assert response.status_code == 201

    data = response.json()

    assert data["id"] is not None
    assert data["event_type"] == "order.created"
    assert data["payload"]["order_id"] == 101

    # Verify that the event belongs to the authenticated tenant.
    saved_event = db_session.scalar(
        select(Event).where(Event.id == data["id"])
    )

    assert saved_event is not None
    assert saved_event.tenant_id == tenant.id


def test_idempotent_replay(client, api_key):
    headers = {
        "X-API-Key": api_key,
        "Idempotency-Key": "order-101"
    }

    body = {
        "event_type": "order.created",
        "payload": {"order_id": 101}
    }

    first_response = client.post(
        "/api/v1/events",
        headers=headers,
        json=body
    )

    second_response = client.post(
        "/api/v1/events",
        headers=headers,
        json=body
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 200

    assert (
        first_response.json()["id"]
        == second_response.json()["id"]
    )


def test_idempotency_key_with_different_payload_returns_409(
    client, api_key
):
    headers = {
        "X-API-Key": api_key,
        "Idempotency-Key": "order-102"
    }

    first_response = client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "event_type": "order.created",
            "payload": {"order_id": 102}
        }
    )

    second_response = client.post(
        "/api/v1/events",
        headers=headers,
        json={
            "event_type": "order.created",
            "payload": {"order_id": 999}
        }
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 409


def test_requests_without_idempotency_key_create_separate_events(
    client, api_key
):
    headers = {"X-API-Key": api_key}

    body = {
        "event_type": "order.created",
        "payload": {"order_id": 103}
    }

    first_response = client.post(
        "/api/v1/events",
        headers=headers,
        json=body
    )

    second_response = client.post(
        "/api/v1/events",
        headers=headers,
        json=body
    )

    assert first_response.status_code == 201
    assert second_response.status_code == 201

    assert (
        first_response.json()["id"]
        != second_response.json()["id"]
    )


def test_tenant_cannot_access_another_tenants_event(
    client,
    tenant,
    api_key,
    second_tenant,
    second_api_key,
):
    # Tenant A creates an event.
    create_response = client.post(
        "/api/v1/events",
        headers={"X-API-Key": api_key},
        json={
            "event_type": "order.created",
            "payload": {
                "order_id": 101
            }
        }
    )

    assert create_response.status_code == 201

    event_id = create_response.json()["id"]

    # Tenant B attempts to access Tenant A's event.
    get_response = client.get(
        f"/api/v1/events/{event_id}",
        headers={"X-API-Key": second_api_key},
    )

    assert get_response.status_code == 404
    assert get_response.json()["detail"] == "Event not found"



def test_tenant_can_access_own_event(client, api_key):
    create_response = client.post(
        "/api/v1/events",
        headers={"X-API-Key": api_key},
        json={
            "event_type": "order.created",
            "payload": {"order_id": 101},
        },
    )

    assert create_response.status_code == 201

    event_id = create_response.json()["id"]

    get_response = client.get(
        f"/api/v1/events/{event_id}",
        headers={"X-API-Key": api_key},
    )

    assert get_response.status_code == 200
    assert get_response.json()["id"] == event_id
    assert get_response.json()["event_type"] == "order.created"



def test_get_nonexistent_event_returns_404(client, api_key):
    response = client.get(
        "/api/v1/events/999999",
        headers={"X-API-Key": api_key},
    )

    assert response.status_code == 404
    assert response.json()["detail"] == "Event not found"
