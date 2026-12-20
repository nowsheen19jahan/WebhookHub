from fastapi import (
    APIRouter,
    Depends,
    Header,
    HTTPException,
    Response,
    status,
)
from sqlalchemy.orm import Session

from app.db.dependencies import get_db
from app.models import Tenant
from app.schemas.event import EventCreate, EventResponse
from app.security.dependencies import get_current_tenant
from app.services.event_service import (
    ingest_event,
    IdempotencyConflictError,
)
from app.repositories.event_repository import get_event_by_id



router = APIRouter(prefix="/events", tags=["Events"])


@router.post(
    "",
    response_model=EventResponse,
    status_code=status.HTTP_201_CREATED,
)
def create_event_endpoint(
    response: Response,
    event_data: EventCreate,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
    idempotency_key: str | None = Header(
        default=None,
        alias="Idempotency-Key",
    ),
):
    try:
        event, is_replay = ingest_event(
            db=db,
            tenant_id=tenant.id,
            event_type=event_data.event_type,
            payload=event_data.payload,
            idempotency_key=idempotency_key,
        )

        if is_replay:
            response.status_code = status.HTTP_200_OK

        return event

    except IdempotencyConflictError as exc:
        raise HTTPException(
            status_code=status.HTTP_409_CONFLICT,
            detail=str(exc),
        ) from exc


@router.get(
    "/{event_id}",
    response_model=EventResponse,
)
def get_event_endpoint(
    event_id: int,
    db: Session = Depends(get_db),
    tenant: Tenant = Depends(get_current_tenant),
):
    event = get_event_by_id(
        db=db,
        event_id=event_id,
        tenant_id=tenant.id,
    )

    if event is None:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="Event not found",
        )

    return event