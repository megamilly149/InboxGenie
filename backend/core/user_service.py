"""User service for managing user records from Clerk authentication."""

import logging
from typing import Optional
import psycopg
from psycopg.rows import dict_row
import os

logger = logging.getLogger(__name__)


class UserService:
    """Handles user record management in the database."""

    def __init__(self):
        self.database_url = os.getenv("DIRECT_URL") or os.getenv("DATABASE_URL")
        if not self.database_url:
            raise ValueError("Database URL not configured")

        # Normalize PostgreSQL URL
        if self.database_url.startswith("postgres://"):
            self.database_url = self.database_url.replace(
                "postgres://", "postgresql://", 1
            )

    def get_or_create_user(self, clerk_id: str, email: Optional[str] = None) -> dict:
        """
        Get existing user or create new user from Clerk data.

        Args:
            clerk_id: Clerk user ID from JWT
            email: User email from JWT

        Returns:
            dict: User record with keys:
                - id: UUID of user
                - clerk_id: Clerk user ID
                - email: User email
                - role: 'admin' or 'user'
                - created_at: Timestamp
                - updated_at: Timestamp
        """
        try:
            with psycopg.connect(
                self.database_url, row_factory=dict_row
            ) as conn:
                with conn.cursor() as cur:
                    # Try to get existing user
                    cur.execute(
                        """
                        SELECT * FROM users WHERE clerk_id = %s
                        """,
                        (clerk_id,),
                    )
                    user = cur.fetchone()

                    if user:
                        # Update email if changed AND new email is not None
                        # Don't overwrite existing email with None/null
                        if email and user["email"] != email:
                            cur.execute(
                                """
                                UPDATE users
                                SET email = %s, updated_at = NOW()
                                WHERE clerk_id = %s
                                RETURNING *
                                """,
                                (email, clerk_id),
                            )
                            conn.commit()
                            user = cur.fetchone()
                            logger.info(
                                f"Updated email for user {clerk_id}: {email}"
                            )
                        return user

                    # Check if user should be admin
                    cur.execute(
                        """
                        SELECT email FROM admin_emails WHERE email = %s
                        """,
                        (email,),
                    )
                    is_admin = cur.fetchone() is not None
                    role = "admin" if is_admin else "user"

                    # Create new user
                    # If email is not available, use a placeholder
                    user_email = email or f"{clerk_id}@clerk.temp"

                    cur.execute(
                        """
                        INSERT INTO users (clerk_id, email, role)
                        VALUES (%s, %s, %s)
                        RETURNING *
                        """,
                        (clerk_id, user_email, role),
                    )
                    conn.commit()
                    user = cur.fetchone()

                    logger.info(
                        f"Created new user: {user_email} (role: {role})"
                    )
                    return user

        except Exception as e:
            logger.error(f"Error managing user record: {str(e)}")
            raise

    def get_user_by_email(self, email: str) -> Optional[dict]:
        """
        Get user by email address.

        Args:
            email: User email

        Returns:
            dict | None: User record or None if not found
        """
        try:
            with psycopg.connect(
                self.database_url, row_factory=dict_row
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT * FROM users WHERE email = %s
                        """,
                        (email,),
                    )
                    return cur.fetchone()
        except Exception as e:
            logger.error(f"Error fetching user by email: {str(e)}")
            return None

    def is_admin(self, email: str) -> bool:
        """
        Check if email is an admin.

        Args:
            email: User email

        Returns:
            bool: True if user is admin
        """
        try:
            with psycopg.connect(
                self.database_url, row_factory=dict_row
            ) as conn:
                with conn.cursor() as cur:
                    cur.execute(
                        """
                        SELECT email FROM admin_emails WHERE email = %s
                        """,
                        (email,),
                    )
                    return cur.fetchone() is not None
        except Exception as e:
            logger.error(f"Error checking admin status: {str(e)}")
            return False


# Singleton instance
_user_service: Optional[UserService] = None


def get_user_service() -> UserService:
    """Get singleton UserService instance."""
    global _user_service
    if _user_service is None:
        _user_service = UserService()
    return _user_service
