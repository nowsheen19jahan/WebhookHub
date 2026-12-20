import pytest

from sqlalchemy import create_engine
from sqlalchemy.engine import make_url
from sqlalchemy.orm import sessionmaker

from fastapi.testclient import TestClient

from app.core.config import settings
from app.db.dependencies import get_db
from app.main import app

from app.models import Tenant
from app.services.api_key_service import create_api_key

# 1. Create a separate engine for testing
database_url = make_url(settings.DATABASE_URL)

if database_url.database != "webhookhub_dev":
    raise RuntimeError("Unexpected development database URL")

test_database_url = database_url.set(
    database="webhookhub_test"
)

test_engine = create_engine(test_database_url)


# 2. Create a session factory for testing
TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    expire_on_commit=False,
    join_transaction_mode="create_savepoint",
)


# 3. Database session fixture
@pytest.fixture
def db_session():

    connection = test_engine.connect()
    transaction = connection.begin()

    db = TestingSessionLocal(bind=connection)

    try:
        yield db
    finally:
        db.close()
        transaction.rollback()
        connection.close()


# 4. FastAPI client fixture
@pytest.fixture
def client(db_session):

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db


    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides.pop(get_db, None)

@pytest.fixture
def tenant(db_session):
    new_tenant = Tenant(
        name="WebhookHub Test Tenant"
    )

    db_session.add(new_tenant)
    db_session.flush()

    return new_tenant


@pytest.fixture
def api_key(db_session, tenant):
    api_key_record, raw_key = create_api_key(
        db=db_session,
        tenant_id=tenant.id,
        name="Pytest Test API Key",
    )

    return raw_key


@pytest.fixture
def second_tenant(db_session):
    new_tenant = Tenant(
        name="WebhookHub Second Test Tenant"
    )
    db_session.add(new_tenant)
    db_session.flush()
    return new_tenant


@pytest.fixture
def second_api_key(db_session, second_tenant):
    api_key_record, raw_key = create_api_key(
        db=db_session,
        tenant_id=second_tenant.id,
        name="Pytest Second API Key",
    )
    return raw_key