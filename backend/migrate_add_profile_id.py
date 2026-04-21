import sqlite3
from pathlib import Path

def migrate_database():

    db_path = Path(__file__).parent / "edumentor.db"
    
    if not db_path.exists():
        print("✓ No existing database found - will be created with correct schema")
        return
    
    print(f"Migrating database: {db_path}")
    
    # Connect to database
    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    
    try:
        cursor.execute("PRAGMA table_info(sessions)")
        columns = [row[1] for row in cursor.fetchall()]
        
        if 'profile_id' in columns:
            print("✓ Column profile_id already exists - no migration needed")
            return
        
        # Add profile_id column
        print("Adding profile_id column to sessions table...")
        cursor.execute("""
            ALTER TABLE sessions 
            ADD COLUMN profile_id TEXT
        """)
        
        # Create index on profile_id
        print("Creating index on profile_id...")
        cursor.execute("""
            CREATE INDEX IF NOT EXISTS idx_sessions_profile 
            ON sessions(profile_id)
        """)
        
        conn.commit()
        print("✓ Migration completed successfully!")
        
    except Exception as e:
        conn.rollback()
        print(f"✗ Migration failed: {e}")
        raise
    
    finally:
        conn.close()

