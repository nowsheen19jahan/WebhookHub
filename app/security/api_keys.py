import hmac
from datetime import datetime, timezone

from sqlalchemy import select
from sqlalchemy.orm import Session

from app.models import APIKey
import secrets
import hashlib


def generate_api_key() -> str:
    random_secret = secrets.token_urlsafe(32)

    return f"wh_live_{random_secret}"


def hash_api_key(api_key: str) -> str:
    return hashlib.sha256(
        api_key.encode("utf-8")
    ).hexdigest()


def get_api_key_prefix(api_key: str) -> str:
    return api_key[:12]


def authenticate_api_key(
    db: Session,
    raw_key: str,
) -> APIKey | None:

    # 1. Calculate the hash of the supplied key
    supplied_hash = hash_api_key(raw_key)

    # 2. Find the matching database record
    api_key = db.scalar(
        select(APIKey).where(
            APIKey.key_hash == supplied_hash
        )
    )

    # 3. Reject unknown keys
    if api_key is None:
        return None

    # 4. Compare hashes safely
    if not hmac.compare_digest(
        supplied_hash,
        api_key.key_hash
    ):
        return None

    # 5. Reject revoked or disabled keys
    if not api_key.is_active:
        return None

    # 6. Reject expired keys
    now = datetime.now(timezone.utc)

    if (
        api_key.expires_at is not None
        and api_key.expires_at <= now
    ):
        return None

    # 7. Return the authenticated API key
    return api_key
