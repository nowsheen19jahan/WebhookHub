# WebhookHub

A multi-tenant webhook management backend built with **FastAPI, PostgreSQL, and SQLAlchemy**.

WebhookHub provides APIs for event ingestion, idempotent event processing, tenant-scoped resource access, and webhook endpoint registration. It includes API-key authentication, encrypted webhook secrets, and standalone HMAC signature utilities.

> **Project status:** Core backend functionality is implemented. Outbound webhook delivery, background workers, and automated retry processing are planned future enhancements.

## Features

### Implemented

- **Multi-tenancy:** Tenant-scoped event and webhook endpoint access.
- **API-key authentication:** Secure random API keys, SHA-256 hash storage, active/inactive status, and expiration validation.
- **Event ingestion:** REST API for accepting and persisting JSON event payloads.
- **Idempotency:** Prevents duplicate event creation for repeated requests using an idempotency key.
- **Conflict detection:** Returns an error when an existing idempotency key is reused with different event data.
- **Webhook endpoint management:** Register and retrieve webhook endpoints.
- **Secret management:** Generate webhook signing secrets and encrypt them using Fernet before database storage.
- **Tenant suspension:** Block API access for suspended tenants.
- **Database migrations:** Version-controlled schema management using Alembic.
- **Automated testing:** Pytest coverage for API behavior, tenant isolation, authentication, encryption, and signature utilities.

### Security

- High-entropy API key generation.
- SHA-256 hashing before API-key persistence.
- Constant-time comparison for signature verification.
- Fernet authenticated encryption for webhook secrets at rest.
- Tenant-scoped database queries to prevent cross-tenant resource access.
- Timestamp freshness validation for signature utilities.

## Tech Stack

| Component | Technology |
|---|---|
| Language | Python |
| API framework | FastAPI |
| Database | PostgreSQL |
| ORM | SQLAlchemy 2.x |
| Migrations | Alembic |
| Validation and configuration | Pydantic, Pydantic Settings |
| Cryptography | Cryptography (Fernet, HMAC-SHA256) |
| Database driver | Psycopg |
| Testing | Pytest |
| ASGI server | Uvicorn |

## Architecture

The application uses a layered backend architecture:

```text
app/
├── api/
│   ├── router.py
│   └── v1/
│       ├── events.py
│       └── endpoints.py
│
├── core/
│   └── config.py
│
├── db/
│   ├── base.py
│   ├── dependencies.py
│   └── session.py
│
├── models/
│   ├── api_key.py
│   ├── event.py
│   ├── tenant.py
│   ├── tenant_membership.py
│   ├── user.py
│   └── webhook_endpoint.py
│
├── repositories/
│   ├── event_repository.py
│   └── webhook_endpoint_repository.py
│
├── schemas/
│   ├── event.py
│   └── webhook_endpoint.py
│
├── security/
│   ├── api_keys.py
│   ├── dependencies.py
│   ├── webhook_encryption.py
│   ├── webhook_secrets.py
│   └── webhook_signatures.py
│
├── services/
│   ├── api_key_service.py
│   ├── event_service.py
│   └── webhook_endpoint_service.py
│
└── main.py

migration/
├── env.py
└── versions/

tests/
```

### Request lifecycle

```text
Client Request
      |
      v
FastAPI Router
      |
      v
Authentication / Dependencies
      |
      v
Service Layer
      |
      v
Repository Layer
      |
      v
PostgreSQL
```

## API Reference

All versioned API routes use the `/api/v1` prefix.

| Method | Endpoint | Description |
|---|---|---|
| GET | `/` | Root welcome response |
| POST | `/api/v1/events` | Ingest an event |
| GET | `/api/v1/events/{event_id}` | Retrieve an event |
| POST | `/api/v1/endpoints` | Register a webhook endpoint |
| GET | `/api/v1/endpoints/{endpoint_id}` | Retrieve a webhook endpoint |

### Authentication

Protected API endpoints use the `X-API-Key` request header.

```http
X-API-Key: wh_live_your_api_key
```

Invalid, inactive, or expired API keys are rejected. Suspended tenants are denied access.

API-key provisioning is currently handled outside the public API routes.

### Event ingestion

Example request:

```http
POST /api/v1/events
X-API-Key: wh_live_your_api_key
Idempotency-Key: order-123
Content-Type: application/json
```

```json
{
  "event_type": "order.created",
  "payload": {
    "order_id": 123,
    "amount": 499
  }
}
```

Idempotency behavior:

- New event: `201 Created`
- Repeated request with the same key and same event data: `200 OK`
- Reuse of the same key with different event data: `409 Conflict`

### Webhook endpoint registration

Example request:

```http
POST /api/v1/endpoints
X-API-Key: wh_live_your_api_key
Content-Type: application/json
```

```json
{
  "name": "Production Endpoint",
  "url": "https://example.com/webhooks"
}
```

The creation response includes the generated signing secret. The secret is encrypted before database storage. Subsequent endpoint retrieval responses exclude the secret.

## Getting Started

### Prerequisites

- Python 3.12+
- PostgreSQL
- Git

### 1. Clone the repository

```bash
git clone https://github.com/nowsheen19jahan/WebhookHub.git
cd WebhookHub
```

### 2. Create a virtual environment

```powershell
python -m venv venv
```

Activate it:

```powershell
.\venv\Scripts\Activate.ps1
```

### 3. Install dependencies

```powershell
pip install -r requirements-dev.txt
```

For runtime-only installation:

```powershell
pip install -r requirements.txt
```

### 4. Create PostgreSQL databases

Create two separate databases:

- `webhookhub_dev`
- `webhookhub_test`

For example, using `psql`:

```sql
CREATE DATABASE webhookhub_dev;
CREATE DATABASE webhookhub_test;
```

### 5. Configure environment variables

Create a `.env` file in the project root.

Generate a Fernet encryption key:

```powershell
python -c "from cryptography.fernet import Fernet; print(Fernet.generate_key().decode())"
```

Configure:

```env
DATABASE_URL=postgresql+psycopg://username:password@localhost:5432/webhookhub_dev
WEBHOOK_ENCRYPTION_KEY=your_generated_fernet_key
```

Replace the database credentials with your local PostgreSQL credentials.

**Important:** Keep `.env` and encryption keys private. Never commit production secrets to Git.

### 6. Apply database migrations

Run migrations against the development database:

```powershell
alembic upgrade head
```

To apply migrations to the test database:

```powershell
$env:WEBHOOKHUB_USE_TEST_DATABASE = "1"
alembic upgrade head
Remove-Item Env:WEBHOOKHUB_USE_TEST_DATABASE
```

The test database switch includes a safety check that requires the configured development database name to be `webhookhub_dev`.

### 7. Start the application

```powershell
uvicorn app.main:app --reload
```

The application will be available at:

```text
http://127.0.0.1:8000
```

Interactive API documentation:

```text
http://127.0.0.1:8000/docs
```

Alternative documentation:

```text
http://127.0.0.1:8000/redoc
```

## Running Tests

Tests use a separate PostgreSQL database named `webhookhub_test`.

Ensure that the test database exists and has the latest migrations applied before running the suite.

```powershell
python -m pytest -v
```

The test configuration:

- Uses a separate SQLAlchemy engine for testing.
- Overrides the application's database dependency.
- Wraps tests in transactions.
- Rolls back the outer transaction after each test.

### Test coverage

- Event creation and idempotency.
- Tenant isolation and resource ownership.
- API-key authentication and expiration.
- Tenant suspension.
- Webhook endpoint registration and retrieval.
- Webhook secret encryption and decryption.
- HMAC signature generation and verification utilities.
- Timestamp freshness and tolerance boundaries.

## Database Migrations

The project uses Alembic for version-controlled schema changes.

Current migration history:

| Revision | Description |
|---|---|
| `552160b2e139` | Initial schema |
| `b052461cad61` | Membership unique constraint |
| `381cc12f4e00` | API keys table |
| `472a4ab5e3fe` | Events table |
| `565c488929c4` | Webhook endpoints table |
| `53cd17509bfa` | Tenant suspension status |

Apply the latest schema:

```powershell
alembic upgrade head
```

Inspect the current revision:

```powershell
alembic current
```

## Roadmap

Planned enhancements:

- Outbound webhook delivery.
- Background job processing and worker architecture.
- Transactional Outbox pattern.
- Automatic retries and exponential backoff.
- Delivery attempt history and status tracking.
- Redis-based job queuing.
- Delivery monitoring and observability.
- Docker-based development and deployment.
- CI/CD automation.

## Current Limitations

Webhook endpoint registration and secret management are implemented, but outbound HTTP delivery is not yet integrated.

HMAC signature utilities are implemented and tested independently; they are not yet connected to an outbound delivery pipeline.

Background workers, automatic retries, and delivery attempt tracking are future enhancements.

## Author

**Nowsheen Jahan**

GitHub: [@nowsheen19jahan](https://github.com/nowsheen19jahan)

Repository: [WebhookHub](https://github.com/nowsheen19jahan/WebhookHub)
