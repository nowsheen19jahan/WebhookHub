from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models import Tenant
from app.schemas.webhook_endpoint import (
    WebhookEndpointCreate,
    WebhookEndpointCreatedResponse,
)
from app.security.dependencies import get_current_tenant
from app.services.webhook_endpoint_service import (
    register_webhook_endpoint,
)

from fastapi import APIRouter, Depends, HTTPException, status

from app.schemas.webhook_endpoint import (
    WebhookEndpointCreate,
    WebhookEndpointCreatedResponse,
    WebhookEndpointResponse,
)

from app.services.webhook_endpoint_service import (
    register_webhook_endpoint,
    get_webhook_endpoint,
)




router = APIRouter(
    prefix="/endpoints",
    tags=["Webhook Endpoints"],
)


@router.post(
    "",
    response_model=WebhookEndpointCreatedResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_webhook_endpoint_endpoint(
    endpoint_data: WebhookEndpointCreate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    endpoint, signing_secret = register_webhook_endpoint(
        db=db,
        tenant_id=tenant.id,
        name=endpoint_data.name,
        url=str(endpoint_data.url),
    )

    return {
        "id": endpoint.id,
        "name": endpoint.name,
        "url": endpoint.url,
        "is_active": endpoint.is_active,
        "signing_secret": signing_secret,
        "created_at": endpoint.created_at,
    }


@router.get(
    "/{endpoint_id}",
    response_model=WebhookEndpointResponse,
)
def retrieve_webhook_endpoint(
    endpoint_id: int,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):

    try:
        endpoint = get_webhook_endpoint(
            db=db,
            endpoint_id=endpoint_id,
            tenant_id=tenant.id,
        )

    except ValueError:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Webhook endpoint not found",
        )

    return endpoint