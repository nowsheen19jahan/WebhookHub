from app.db.session import SessionLocal
from app.services.api_key_service import create_api_key

db = SessionLocal()

try:
    api_key, raw_key = create_api_key(
        db=db,
        tenant_id=1,
        name="Swagger Testing Key",
    )

    print("API Key ID:", api_key.id)
    print("Tenant ID:", api_key.tenant_id)
    print("API Key:", raw_key)

finally:
    db.close()