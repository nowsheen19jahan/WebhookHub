from sqlalchemy.orm import Session

from sqlalchemy.dialects.postgresql import insert as pg_insert

from app.models import Event

def create_event(
        db: Session,
        tenant_id: int,
        event_type: str,
        payload: dict,
        idempotency_key: str | None = None,
) -> Event:

    event = Event(
        tenant_id = tenant_id,
        event_type = event_type,
        payload = payload,
        idempotency_key = idempotency_key
    )

    db.add(event)
    db.flush()

    return event

def create_event_if_new(
    db: Session,
    tenant_id: int,
    event_type: str,
    payload: dict,
    idempotency_key: str,
) -> Event | None:

    statement = (
        pg_insert(Event)
        .values(
            tenant_id=tenant_id,
            event_type=event_type,
            payload=payload,
            idempotency_key=idempotency_key,
        )
        .on_conflict_do_nothing(
            constraint="uq_event_tenant_idempotency"
        )
        .returning(Event)
    )

    event = db.scalars(statement).one_or_none()

    return event



def get_event_by_id(
    db: Session,
    tenant_id: int,
    event_id: int,
) -> Event | None:

    return db.query(Event).filter(
        Event.id == event_id,
        Event.tenant_id == tenant_id,
    ).first()


def get_by_idempotency_key(
    db: Session,
    tenant_id: int,
    idempotency_key: str,
) -> Event | None:

    return db.query(Event).filter(
        Event.tenant_id == tenant_id,
        Event.idempotency_key == idempotency_key,
    ).first()


