import sqlite3
import os
from pathlib import Path


def _resolve_db_path() -> Path:
    database_url = os.getenv("DATABASE_URL")
    if database_url and database_url.startswith("sqlite:///./"):
        relative_db_path = database_url.replace("sqlite:///./", "")
        return Path(__file__).parent / relative_db_path

    if os.getenv("DB_PATH"):
        return Path(os.getenv("DB_PATH"))

    return Path(__file__).parent / "edumentor.db"


def migrate_database():
    db_path = _resolve_db_path()

    if not db_path.exists():
        print("✓ No existing database found - will be created with correct schema")
        return

    print(f"Migrating database: {db_path}")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()

    try:
        cursor.execute("PRAGMA table_info(sessions)")
        columns = [row[1] for row in cursor.fetchall()]

        if "question_count" in columns:
            print("✓ Column question_count already exists - no migration needed")
            return

        print("Adding question_count column to sessions table...")
        cursor.execute(
            "ALTER TABLE sessions ADD COLUMN question_count INTEGER DEFAULT 0 NOT NULL"
        )
        conn.commit()
        print("✓ Migration completed successfully!")
    except Exception as e:
        conn.rollback()
        print(f"✗ Migration failed: {e}")
        raise
    finally:
        conn.close()

