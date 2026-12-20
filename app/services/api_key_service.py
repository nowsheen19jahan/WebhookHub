from datetime import datetime

from sqlalchemy.orm import Session

from app.models import APIKey, Tenant

from app.security.api_keys import (
    generate_api_key,
    hash_api_key,
    get_api_key_prefix
)


def create_api_key(
        db: Session,
        tenant_id: int,
        name: str,
        expires_at: datetime | None = None,
) -> tuple[APIKey, str]:

    # 1. verify that the tenant exists
    tenant = db.get(Tenant, tenant_id)

    if tenant is None:
        raise ValueError("Tenant does not exist")

    # 2. Generate the original API Key
    raw_key = generate_api_key()

    # 3. Calculate its hash
    key_hash = hash_api_key(raw_key)

    # 4. Extract its display prefix
    key_prefix = get_api_key_prefix(raw_key)

    # 5. Create the database object
    api_key = APIKey(
        tenant_id = tenant_id,
        name = name,
        key_hash = key_hash,
        key_prefix = key_prefix,
        expires_at = expires_at
    )

    # 6. Persist it
    try:
        db.add(api_key)
        db.commit()
        db.refresh(api_key)

    except Exception:
        db.rollback()
        raise

    return api_key, raw_key
