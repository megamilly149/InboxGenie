#!/usr/bin/env python
"""
Setup script for initializing the Supabase database for RAG.
Run this once to create tables and functions.
"""

import os
from pathlib import Path
import psycopg
from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_ROOT.parent


def _load_env() -> None:
    """Load environment variables from backend/.env then repo/.env (non-fatal)."""
    backend_env = BACKEND_ROOT / ".env"
    repo_env = REPO_ROOT / ".env"
    if backend_env.exists():
        load_dotenv(backend_env, override=False)
    if repo_env.exists():
        load_dotenv(repo_env, override=False)


def setup_database() -> bool:
    """Initialize database with required tables and functions."""

    _load_env()
    database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")
    if not database_url:
        print("Error: DIRECT_URL or DATABASE_URL not found in environment variables")
        return False

    if database_url.startswith("postgres://"):
        database_url = database_url.replace("postgres://", "postgresql://", 1)

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cur:
                # Enable vector extension
                cur.execute("CREATE EXTENSION IF NOT EXISTS vector;")

                # Create email_documents table
                cur.execute(
                    """
                    CREATE TABLE IF NOT EXISTS email_documents (
                        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
                        email VARCHAR(255) NOT NULL,
                        chunk_id VARCHAR(255) NOT NULL,
                        content TEXT NOT NULL,
                        embedding vector(1536),
                        metadata JSONB DEFAULT '{}',
                        created_at TIMESTAMP WITH TIME ZONE DEFAULT NOW(),
                        updated_at TIMESTAMP WITH TIME ZONE DEFAULT NOW()
                    );
                    """
                )

                # Create indexes
                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_email_documents_email 
                    ON email_documents(email);
                    """
                )

                cur.execute(
                    """
                    CREATE INDEX IF NOT EXISTS idx_email_documents_embedding 
                    ON email_documents USING ivfflat (embedding vector_cosine_ops);
                    """
                )

                # Create similarity search function
                cur.execute(
                    """
                    CREATE OR REPLACE FUNCTION match_email_documents(
                        query_embedding vector(1536),
                        user_email text,
                        match_threshold float DEFAULT 0.3,
                        match_count int DEFAULT 10
                    )
                    RETURNS TABLE (
                        id UUID,
                        email text,
                        chunk_id text,
                        content text,
                        metadata jsonb,
                        similarity float
                    )
                    LANGUAGE plpgsql
                    AS $$
                    BEGIN
                        RETURN QUERY
                        SELECT 
                            ed.id,
                            ed.email::text,  -- Cast VARCHAR to text for compatibility
                            ed.chunk_id::text,  -- Cast VARCHAR to text for compatibility
                            ed.content::text,  -- Explicit cast for consistency
                            ed.metadata,
                            1 - (ed.embedding <=> query_embedding) as similarity
                        FROM email_documents ed
                        WHERE ed.email = user_email
                            AND 1 - (ed.embedding <=> query_embedding) >= match_threshold
                        ORDER BY ed.embedding <=> query_embedding
                        LIMIT match_count;
                    END;
                    $$;
                    """
                )

                conn.commit()
                print("✓ Database setup completed successfully!")
                return True
    except Exception as e:  # noqa: BLE001
        print(f"Error setting up database: {e}")
        return False


if __name__ == "__main__":
    setup_database()


