"""Clerk authentication and authorization for FastAPI."""

import os
import logging
from typing import Optional
from fastapi import HTTPException, Depends, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
import jwt
from jwt import PyJWKClient
from functools import lru_cache

logger = logging.getLogger(__name__)

security = HTTPBearer()

# Admin email addresses with access to admin routes
ADMIN_EMAILS = [
    "hamadatutors@gmail.com",
    "meaganprice@student.fullsail.edu",
]


class ClerkAuth:
    """Handles Clerk JWT authentication and authorization."""

    def __init__(self):
        self.clerk_issuer = os.getenv("CLERK_ISSUER")
        if not self.clerk_issuer:
            raise ValueError("CLERK_ISSUER environment variable not set")

        # Initialize JWKS client for fetching Clerk's public keys
        jwks_url = f"{self.clerk_issuer}/.well-known/jwks.json"
        self.jwks_client = PyJWKClient(jwks_url)
        logger.info(f"ClerkAuth initialized with issuer: {self.clerk_issuer}")

    async def verify_token(
        self, credentials: HTTPAuthorizationCredentials = Depends(security)
    ) -> dict:
        """
        Verify Clerk JWT token and return decoded payload.

        Args:
            credentials: HTTP Bearer token from Authorization header

        Returns:
            dict: Decoded JWT payload containing user info

        Raises:
            HTTPException: If token is invalid or expired
        """
        token = credentials.credentials

        try:
            # Get signing key from Clerk's JWKS
            signing_key = self.jwks_client.get_signing_key_from_jwt(token)

            # Decode and verify the token
            payload = jwt.decode(
                token,
                signing_key.key,
                algorithms=["RS256"],
                issuer=self.clerk_issuer,
                options={
                    "verify_signature": True,
                    "verify_exp": True,
                    "verify_iat": True,
                    "verify_iss": True,
                },
            )

            logger.debug(f"Token verified for user: {payload.get('sub')}")
            return payload

        except jwt.ExpiredSignatureError:
            logger.warning("Token expired")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Token has expired",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except jwt.InvalidTokenError as e:
            logger.warning(f"Invalid token: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid authentication credentials",
                headers={"WWW-Authenticate": "Bearer"},
            )
        except Exception as e:
            logger.error(f"Unexpected error during token verification: {str(e)}")
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Authentication failed",
                headers={"WWW-Authenticate": "Bearer"},
            )

    async def get_current_user(
        self, token_payload: dict = Depends(verify_token)
    ) -> dict:
        """
        Get current authenticated user from token payload.

        Args:
            token_payload: Decoded JWT payload

        Returns:
            dict: User information with keys:
                - user_id: Clerk user ID
                - email: User email address (may be None if not configured)
                - email_verified: Whether email is verified
        """
        # Extract email from JWT token
        # Clerk requires custom JWT template configuration to include email
        email = None

        # Method 1: Direct email claim (requires custom JWT template)
        email = token_payload.get("email")

        # Method 2: Try getting from email_addresses array
        if not email:
            email_addresses = token_payload.get("email_addresses", [])
            if email_addresses and len(email_addresses) > 0:
                # email_addresses can be array of strings or array of objects
                for email_item in email_addresses:
                    if isinstance(email_item, str):
                        email = email_item
                        break
                    elif isinstance(email_item, dict):
                        email = email_item.get("email_address")
                        if email:
                            break

        # Method 3: Try primary_email_address_id and look it up
        if not email and "primary_email_address_id" in token_payload:
            # This requires the full user object, not available in JWT
            # User needs to configure JWT template to include email directly
            pass

        # Log warning if email not found
        if not email:
            logger.warning(
                f"Could not extract email from token for user {token_payload.get('sub')}. "
                f"Please configure Clerk JWT template to include 'email' claim. "
                f"Available claims: {list(token_payload.keys())}"
            )

        return {
            "user_id": token_payload.get("sub"),
            "email": email,
            "email_verified": token_payload.get("email_verified", False),
            "session_claims": token_payload,
        }

    async def require_admin(
        self, token_payload: dict = Depends(verify_token)
    ) -> dict:
        """
        Require admin role for route access.

        Args:
            token_payload: Decoded JWT payload

        Returns:
            dict: Admin user information

        Raises:
            HTTPException: If user is not an admin
        """
        email = token_payload.get("email")

        if not email:
            logger.warning("Token missing email claim")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Email claim missing from token",
            )

        if email not in ADMIN_EMAILS:
            logger.warning(f"Non-admin user attempted admin access: {email}")
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="Admin access required",
            )

        logger.info(f"Admin access granted to: {email}")
        return {
            "user_id": token_payload.get("sub"),
            "email": email,
            "is_admin": True,
            "session_claims": token_payload,
        }


@lru_cache
def get_clerk_auth() -> ClerkAuth:
    """
    Get singleton instance of ClerkAuth.

    Returns:
        ClerkAuth: Singleton authentication handler
    """
    return ClerkAuth()


# Convenience dependency for use in routes
clerk_auth = get_clerk_auth()


# FastAPI dependencies for easy use in routes
async def require_auth(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Require authentication - returns user info."""
    auth = get_clerk_auth()
    token_payload = await auth.verify_token(credentials)
    return await auth.get_current_user(token_payload)


async def require_admin_auth(
    credentials: HTTPAuthorizationCredentials = Depends(security),
) -> dict:
    """Require admin authentication - returns admin user info."""
    auth = get_clerk_auth()
    token_payload = await auth.verify_token(credentials)
    return await auth.require_admin(token_payload)
