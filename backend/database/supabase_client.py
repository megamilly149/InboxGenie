import os
from typing import List, Dict, Any, Optional
import logging

from psycopg import connect as pg_connect
from psycopg.rows import dict_row
from psycopg.types.json import Json
from pgvector.psycopg import register_vector, Vector

try:
    from supabase import create_client, Client
except Exception:  # pragma: no cover
    create_client = None  # type: ignore
    Client = object  # type: ignore


logger = logging.getLogger(__name__)


class SupabaseVectorClient:
    """Manages Supabase vector database operations."""

    def __init__(self):
        self.supabase_url = os.getenv("SUPABASE_URL")
        self.supabase_key = os.getenv("SUPABASE_SERVICE_KEY")
        self.database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")

        # Determine mode: REST (Supabase) or direct psycopg
        if self.supabase_url and self.supabase_key:
            if create_client is None:
                raise ValueError("supabase client library not available")
            self.mode = "rest"
            self.client: Optional[Client] = create_client(self.supabase_url, self.supabase_key)  # type: ignore
        elif self.database_url:
            self.mode = "psycopg"
            # Normalize PostgreSQL URL
            if self.database_url.startswith("postgres://"):
                self.database_url = self.database_url.replace("postgres://", "postgresql://", 1)
            self.client = None
        else:
            raise ValueError(
                "Missing configuration: provide SUPABASE_URL + SUPABASE_SERVICE_KEY or DIRECT_URL/DATABASE_URL"
            )

    def insert_documents(self, documents: List[Dict[str, Any]]) -> bool:
        """Insert document chunks with embeddings into database."""
        try:
            if not documents:
                return True
            if self.mode == "rest":
                assert self.client is not None
                self.client.table("email_documents").insert(documents).execute()
                logger.info("Inserted %d document chunks (REST)", len(documents))
                return True
            # psycopg mode
            assert self.database_url is not None
            with pg_connect(self.database_url, row_factory=dict_row) as conn:
                register_vector(conn)
                with conn.cursor() as cur:
                    rows = [
                        (
                            d["email"],
                            d["chunk_id"],
                            d["content"],
                            Vector(d["embedding"]),
                            Json(d.get("metadata", {})),
                        )
                        for d in documents
                    ]
                    cur.executemany(
                        """
                        INSERT INTO email_documents (email, chunk_id, content, embedding, metadata)
                        VALUES (%s, %s, %s, %s, %s)
                        ON CONFLICT DO NOTHING
                        """,
                        rows,
                    )
                    conn.commit()
            logger.info("Inserted %d document chunks (psycopg)", len(documents))
            return True
        except Exception as e:
            logger.error("Error inserting documents: %s", e)
            return False

    def similarity_search(
        self,
        query_embedding: List[float],
        email: str,
        threshold: float = 0.3,
        limit: int = 10,
    ) -> List[Dict[str, Any]]:
        """Perform similarity search for a given email."""
        try:
            if self.mode == "rest":
                assert self.client is not None
                embedding_str = "[" + ",".join(str(x) for x in query_embedding) + "]"
                response = self.client.rpc(
                    "match_email_documents",
                    {
                        "query_embedding": embedding_str,
                        "user_email": email,
                        "match_threshold": threshold,
                        "match_count": limit,
                    },
                ).execute()
                return response.data if getattr(response, "data", None) else []
            # psycopg mode
            assert self.database_url is not None
            with pg_connect(self.database_url, row_factory=dict_row) as conn:
                register_vector(conn)
                with conn.cursor() as cur:
                    cur.execute(
                        "SELECT * FROM match_email_documents(%s, %s, %s, %s)",
                        (Vector(query_embedding), email, threshold, limit),
                    )
                    rows = cur.fetchall()
                    return list(rows)
        except Exception as e:
            logger.error("Error in similarity search: %s", e)
            return []

    def delete_user_documents(self, email: str) -> bool:
        """Delete all documents for a specific email."""
        try:
            if self.mode == "rest":
                assert self.client is not None
                self.client.table("email_documents").delete().eq("email", email).execute()
                logger.info("Deleted documents for email: %s (REST)", email)
                return True
            assert self.database_url is not None
            with pg_connect(self.database_url) as conn:
                with conn.cursor() as cur:
                    cur.execute("DELETE FROM email_documents WHERE email = %s", (email,))
                    conn.commit()
            logger.info("Deleted documents for email: %s (psycopg)", email)
            return True
        except Exception as e:
            logger.error("Error deleting documents: %s", e)
            return False
    
    def get_processed_emails(self, email_filter: Optional[str] = None) -> set:
        """Get set of email IDs that have already been processed.
        
        Args:
            email_filter: Optional email address to filter by
            
        Returns:
            Set of email_id values from metadata for resume capability
        """
        try:
            if self.mode == "rest":
                assert self.client is not None
                query = self.client.table("email_documents").select("metadata")
                if email_filter:
                    query = query.eq("email", email_filter)
                response = query.execute()
                
                email_ids = set()
                if response.data:
                    for row in response.data:
                        if row.get("metadata") and row["metadata"].get("email_id"):
                            email_ids.add(row["metadata"]["email_id"])
                return email_ids
            
            # psycopg mode
            assert self.database_url is not None
            with pg_connect(self.database_url, row_factory=dict_row) as conn:
                with conn.cursor() as cur:
                    if email_filter:
                        cur.execute(
                            "SELECT DISTINCT metadata->>'email_id' as email_id FROM email_documents WHERE email = %s AND metadata->>'email_id' IS NOT NULL",
                            (email_filter,)
                        )
                    else:
                        cur.execute(
                            "SELECT DISTINCT metadata->>'email_id' as email_id FROM email_documents WHERE metadata->>'email_id' IS NOT NULL"
                        )
                    rows = cur.fetchall()
                    return {row["email_id"] for row in rows if row["email_id"]}
        except Exception as e:
            logger.warning("Could not get processed emails: %s", e)
            return set()
    
    def batch_insert_documents(self, documents: List[Dict[str, Any]], batch_size: int = 100) -> bool:
        """Insert documents in smaller batches with retry logic.
        
        Args:
            documents: List of document chunks to insert
            batch_size: Maximum number of documents per batch
            
        Returns:
            True if all batches inserted successfully
        """
        if not documents:
            return True
            
        success = True
        for i in range(0, len(documents), batch_size):
            batch = documents[i : i + batch_size]
            retry_count = 0
            max_retries = 3
            
            while retry_count < max_retries:
                try:
                    if not self.insert_documents(batch):
                        raise Exception("Insert returned False")
                    break
                except Exception as e:
                    retry_count += 1
                    if retry_count >= max_retries:
                        logger.error("Failed to insert batch after %d retries: %s", max_retries, e)
                        success = False
                        break
                    logger.warning("Retrying batch insert (attempt %d/%d): %s", retry_count, max_retries, e)
                    import time
                    time.sleep(2 ** retry_count)  # Exponential backoff
        
        return success


