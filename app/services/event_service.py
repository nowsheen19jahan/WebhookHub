from sqlalchemy.orm import Session

from app.models import Event
from app.repositories.event_repository import (
    create_event,
    create_event_if_new,
    get_by_idempotency_key,
)



class IdempotencyConflictError(Exception):
    pass


def ingest_event(
    db: Session,
    tenant_id: int,
    event_type: str,
    payload: dict,
    idempotency_key: str | None = None,
) -> tuple[Event, bool]:

    try:
        # Case 1: No idempotency key
        if idempotency_key is None:
            event = create_event(
                db=db,
                tenant_id=tenant_id,
                event_type=event_type,
                payload=payload,
                idempotency_key=None,
            )

            db.commit()
            db.refresh(event)

            return event, False

        # Case 2: Attempt an atomic insert
        event = create_event_if_new(
            db=db,
            tenant_id=tenant_id,
            event_type=event_type,
            payload=payload,
            idempotency_key=idempotency_key,
        )

        # New event was inserted
        if event is not None:
            db.commit()
            db.refresh(event)

            return event, False

        # Case 3: Event already exists
        existing_event = get_by_idempotency_key(
            db=db,
            tenant_id=tenant_id,
            idempotency_key=idempotency_key,
        )

        if existing_event is None:
            raise RuntimeError(
                "Conflicting event was not found"
            )

        # Check whether the existing event has the same data
        if (
            existing_event.event_type != event_type
            or existing_event.payload != payload
        ):
            raise IdempotencyConflictError(
                "Idempotency key was already used "
                "with different event data"
            )

        db.commit()

        return existing_event, True

    except Exception:
        db.rollback()
        raise
