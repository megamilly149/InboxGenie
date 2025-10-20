#!/usr/bin/env python
"""Create relational schema to support categorization evaluations."""

from __future__ import annotations

import os
import sys
from pathlib import Path

import psycopg
from dotenv import load_dotenv


BACKEND_ROOT = Path(__file__).resolve().parent.parent
REPO_ROOT = BACKEND_ROOT.parent


def _load_env() -> None:
    """Load environment variables from backend/.env then repo/.env (best effort)."""

    backend_env = BACKEND_ROOT / ".env"
    repo_env = REPO_ROOT / ".env"
    if backend_env.exists():
        load_dotenv(backend_env, override=False)
    if repo_env.exists():
        load_dotenv(repo_env, override=False)


def _get_database_url() -> str | None:
    database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")
    if database_url and database_url.startswith("postgres://"):
        return database_url.replace("postgres://", "postgresql://", 1)
    return database_url


SCHEMA_STATEMENTS = [
    """
    CREATE EXTENSION IF NOT EXISTS pgcrypto;
    """,
    """
    CREATE TABLE IF NOT EXISTS categorization_eval_samples (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        external_id TEXT UNIQUE NOT NULL,
        email_subject TEXT,
        email_text TEXT NOT NULL,
        prompt_version TEXT NOT NULL,
        reference_model_name TEXT,
        reference_category TEXT,
        reference_confidence NUMERIC(4, 3),
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW()
    );
    """,
    """
    CREATE TABLE IF NOT EXISTS categorization_eval_model_predictions (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        sample_id UUID NOT NULL REFERENCES categorization_eval_samples(id) ON DELETE CASCADE,
        model_name TEXT NOT NULL,
        predicted_category TEXT NOT NULL,
        confidence NUMERIC(4, 3),
        latency_ms INTEGER,
        model_response JSONB NOT NULL DEFAULT '{}'::jsonb,
        created_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE(sample_id, model_name)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_categorization_eval_model_predictions_sample
        ON categorization_eval_model_predictions(sample_id);
    """,
    """
    CREATE TABLE IF NOT EXISTS categorization_eval_responses (
        id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
        sample_id UUID NOT NULL REFERENCES categorization_eval_samples(id) ON DELETE CASCADE,
        user_id UUID NOT NULL REFERENCES users(id) ON DELETE CASCADE,
        human_category TEXT NOT NULL,
        submitted_at TIMESTAMPTZ DEFAULT NOW(),
        updated_at TIMESTAMPTZ DEFAULT NOW(),
        UNIQUE(sample_id, user_id)
    );
    """,
    """
    CREATE INDEX IF NOT EXISTS idx_categorization_eval_responses_sample
        ON categorization_eval_responses(sample_id);
    """,
    """
    CREATE OR REPLACE VIEW categorization_eval_consensus AS
    WITH vote_counts AS (
        SELECT
            r.sample_id,
            r.human_category,
            COUNT(*) AS votes,
            ROW_NUMBER() OVER (
                PARTITION BY r.sample_id
                ORDER BY COUNT(*) DESC, MAX(r.updated_at) DESC
            ) AS row_rank,
            MAX(r.updated_at) AS last_vote_at,
            COUNT(*) OVER (PARTITION BY r.sample_id) AS total_votes
        FROM categorization_eval_responses r
        GROUP BY r.sample_id, r.human_category
    ),
    majority AS (
        SELECT
            sample_id,
            human_category AS majority_category,
            votes AS majority_votes,
            total_votes,
            last_vote_at
        FROM vote_counts
        WHERE row_rank = 1
    ),
    second_place AS (
        SELECT
            sample_id,
            votes AS runner_up_votes
        FROM vote_counts
        WHERE row_rank = 2
    )
    SELECT
        m.sample_id,
        m.majority_category,
        m.majority_votes,
        m.total_votes,
        COALESCE(s.runner_up_votes, 0) AS runner_up_votes,
        (m.total_votes < 2 OR COALESCE(s.runner_up_votes, 0) = m.majority_votes) AS needs_review,
        m.last_vote_at
    FROM majority m
    LEFT JOIN second_place s ON m.sample_id = s.sample_id;
    """,
]


def setup_eval_tables() -> bool:
    """Create or update evaluation tables."""

    _load_env()
    database_url = _get_database_url()
    if not database_url:
        print("Error: DIRECT_URL or DATABASE_URL not configured")
        return False

    try:
        with psycopg.connect(database_url) as conn:
            with conn.cursor() as cur:
                for statement in SCHEMA_STATEMENTS:
                    cur.execute(statement)
            conn.commit()
        print("✓ Evaluation tables are ready")
        return True
    except Exception as exc:  # noqa: BLE001
        print(f"Error creating evaluation tables: {exc}")
        return False


if __name__ == "__main__":
    success = setup_eval_tables()
    sys.exit(0 if success else 1)
