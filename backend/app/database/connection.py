from collections.abc import Generator

from sqlalchemy import create_engine, event
from sqlalchemy.orm import Session, sessionmaker

from backend.app.core.config import get_settings
from backend.app.database.base import Base


# ==========================================
# Settings
# ==========================================

settings = get_settings()


# ==========================================
# Database Engine
# ==========================================

engine = create_engine(
    settings.DATABASE_URL,
    connect_args={
        "check_same_thread": False,
        "timeout": 30
    },
    echo=False
)


# ==========================================
# Enable SQLite Foreign Keys
# ==========================================

@event.listens_for(engine, "connect")
def enable_foreign_keys(
    dbapi_connection,
    connection_record
):

    cursor = dbapi_connection.cursor()

    cursor.execute("PRAGMA foreign_keys=ON")

    cursor.close()


# ==========================================
# Session Factory
# ==========================================

SessionLocal = sessionmaker(
    bind=engine,
    autoflush=False,
    expire_on_commit=False
)


# ==========================================
# Database Dependency
# ==========================================

def get_db() -> Generator[Session, None, None]:

    db = SessionLocal()

    try:

        yield db

    except Exception:

        db.rollback()

        raise

    finally:

        db.close()


# ==========================================
# Initialize Database
# ==========================================

def init_db() -> None:

    from backend.app import models

    settings.initialize_directories()

    Base.metadata.create_all(bind=engine)