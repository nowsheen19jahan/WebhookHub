from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.core.config import settings


# 1. Create the SQLAlchemy Engine
engine = create_engine(
    settings.DATABASE_URL,
    pool_pre_ping = True
)


# 2. Create the Session factory
SessionLocal = sessionmaker(
    bind = engine,
    autoflush = False,
    expire_on_commit = False
)
