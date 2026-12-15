from sqlalchemy import text, inspect

from backend.app.core.config import get_settings

from backend.app.database.connection import (
    engine,
    SessionLocal,
    init_db
)


def main():

    settings = get_settings()

    print("=" * 60)
    print("NeuroTutor Database Connection Test")
    print("=" * 60)

    # Initialize database

    init_db()

    print("\nDatabase initialized successfully!")

    print("\nDatabase URL:")
    print(settings.DATABASE_URL)

    print("\nDatabase File:")
    print(settings.DATABASE_PATH)

    print(
        "\nDatabase Exists:",
        settings.DATABASE_PATH.exists()
    )

    # Test connection

    with engine.connect() as connection:

        result = connection.execute(
            text("SELECT 1")
        )

        assert result.scalar_one() == 1

        print("\nConnection Test: Passed")

        # Check SQLite version

        version = connection.execute(
            text("SELECT sqlite_version()")
        ).scalar_one()

        print("SQLite Version:", version)

        # Check foreign keys

        foreign_keys = connection.execute(
            text("PRAGMA foreign_keys")
        ).scalar_one()

        print("Foreign Keys Enabled:", bool(foreign_keys))

        assert foreign_keys == 1

    # Test session

    with SessionLocal() as db:

        result = db.execute(
            text("SELECT 100")
        ).scalar_one()

        assert result == 100

        print("Session Test: Passed")

    # Inspect tables

    inspector = inspect(engine)

    tables = inspector.get_table_names()

    print("\nExisting Tables:", tables)

    print("\nAll database connection tests passed!")


if __name__ == "__main__":
    main()