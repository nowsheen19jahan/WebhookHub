from fastapi import Depends, Header, HTTPException, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models import APIKey, Tenant
from app.security.api_keys import authenticate_api_key

def get_current_tenant(
    db: Session = Depends(get_db),
    api_key: str | None = Header(default=None, alias="X-API-Key"),
) -> Tenant:

    if not api_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing or invalid",
        )

    authenticated_key = authenticate_api_key(
        db=db,
        raw_key=api_key
    )

    

    if authenticated_key is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing or invalid",
        )

    tenant = db.get(Tenant, authenticated_key.tenant_id)

    

    if tenant is None:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="API key missing or invalid",
        )

    if tenant.is_suspended:
        raise HTTPException(
            status_code=status.HTTP_403_FORBIDDEN,
            detail="Tenant account is suspended",
        )

    return tenant

