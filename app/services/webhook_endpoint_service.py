from sqlalchemy.orm import Session

from app.models.webhook_endpoint import WebhookEndpoint
from app.repositories.webhook_endpoint_repository import (
    create_webhook_endpoint,
)
from app.security.webhook_secrets import generate_webhook_secret
from app.security.webhook_encryption import encrypt_secret

from app.repositories.webhook_endpoint_repository import (
    create_webhook_endpoint,
    get_webhook_endpoint_by_id,
)



def register_webhook_endpoint(
    db: Session,
    tenant_id: int,
    name: str,
    url: str,
) -> tuple[WebhookEndpoint, str]:

    # 1. Generate a new plaintext signing secret.
    signing_secret = generate_webhook_secret()

    try:
        # 2. Encrypt the secret before database storage.
        secret_encrypted = encrypt_secret(signing_secret)

        # 3. Create the endpoint inside the current transaction.
        endpoint = create_webhook_endpoint(
            db=db,
            tenant_id=tenant_id,
            name=name,
            url=url,
            secret_encrypted=secret_encrypted,
        )

        # 4. Load generated database values before committing.
        db.refresh(endpoint)

        # 5. Commit the transaction.
        db.commit()

        # 6. Return the endpoint and plaintext secret.
        return endpoint, signing_secret

    except Exception:
        db.rollback()
        raise


def get_webhook_endpoint(
    db: Session,
    endpoint_id: int,
    tenant_id: int,
) -> WebhookEndpoint:

    endpoint = get_webhook_endpoint_by_id(
        db=db,
        endpoint_id=endpoint_id,
        tenant_id=tenant_id,
    )

    if endpoint is None:
        raise ValueError("Webhook endpoint not found")

    return endpoint