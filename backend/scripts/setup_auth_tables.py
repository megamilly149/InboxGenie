#!/usr/bin/env python
"""
Setup authentication tables for Clerk integration.
Creates users and admin_emails tables.
"""

import os
import sys
from pathlib import Path
import psycopg
from dotenv import load_dotenv

# Add backend to path
BACKEND_ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(BACKEND_ROOT))

# Load environment variables
load_dotenv(BACKEND_ROOT / ".env")


def setup_auth_tables() -> bool:
    """Initialize authentication-related database tables."""

    database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")
    if not database_url:
        print("Error: DIRECT_URL or DATABASE_URL not found in environment variables")
        return False

    # Normalize PostgreSQL URL
    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    try:
        print(f"Connecting to database...")
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cur:
                print("Creating users table...")
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS users (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        clerk_id VARCHAR UNIQUE NOT NULL,
                        email VARCHAR UNIQUE NOT NULL,
                        role VARCHAR CHECK (role IN ('admin', 'user')) DEFAULT 'user',
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                    """
                )

                print("Creating index on users.email...")
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_users_email
                    ON users(email);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_users_clerk_id
                    ON users(clerk_id);
                    """
                )

                print("Creating admin_emails table...")
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS admin_emails (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        email VARCHAR UNIQUE NOT NULL,
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                    """
                )

                print("Seeding admin emails...")
                admin_emails = [
                    "hamadatutors@gmail.com",
                    "meaganprice@student.fullsail.edu",
                ]

                for email in admin_emails:
                    cur.execute(
                        """
                        INSERT INTO admin_emails (email)
                        VALUES (%s)
                        ON CONFLICT (email) DO NOTHING;
                        """,
                        (email,),
                    )
                    print(f"  - Added admin email: {email}")

                conn.commit()
                print("\n✓ Authentication tables setup completed successfully!")
                print("\nCreated tables:")
                print("  - users (id, clerk_id, email, role, created_at, updated_at)")
                print("  - admin_emails (id, email, created_at)")
                print("\nAdmin emails configured:")
                for email in admin_emails:
                    print(f"  - {email}")
                return True

    except Exception as e:
        print(f"Error setting up authentication tables: {e}")
        return False


if __name__ == "__main__":
    success = setup_auth_tables()
    sys.exit(0 if success else 1)
