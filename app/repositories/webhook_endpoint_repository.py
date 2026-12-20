from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models.webhook_endpoint import WebhookEndpoint


def create_webhook_endpoint(
    db: Session,
    tenant_id: int,
    name: str,
    url: str,
    secret_encrypted: str,
) -> WebhookEndpoint:

    endpoint = WebhookEndpoint(
        tenant_id=tenant_id,
        name=name,
        url=url,
        secret_encrypted=secret_encrypted,
    )

    db.add(endpoint)

    # Send INSERT to the database without committing the transaction.
    db.flush()

    return endpoint


def get_webhook_endpoint_by_id(
    db: Session,
    endpoint_id: int,
    tenant_id: int,
) -> WebhookEndpoint | None:

    statement = select(WebhookEndpoint).where(
        WebhookEndpoint.id == endpoint_id,
        WebhookEndpoint.tenant_id == tenant_id,
    )

    return db.scalar(statement)
