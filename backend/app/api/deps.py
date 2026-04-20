"""
FastAPI dependency for extracting and validating the Supabase JWT.
The frontend sends the Supabase access_token in the Authorization header.
"""

import logging
from fastapi import Depends, HTTPException, status
from fastapi.security import HTTPBearer, HTTPAuthorizationCredentials
from app.core.database import get_public_db

logger = logging.getLogger(__name__)
bearer = HTTPBearer()


async def get_current_user(
    credentials: HTTPAuthorizationCredentials = Depends(bearer),
) -> dict:
    """
    Validates the Supabase JWT and returns the user dict.
    Raises 401 if invalid/expired.
    """
    token = credentials.credentials
    try:
        db = get_public_db()
        result = db.auth.get_user(token)
        if not result or not result.user:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
            )
        return {"id": result.user.id, "email": result.user.email, **result.user.user_metadata}
    except HTTPException:
        raise
    except Exception as exc:
        logger.warning(f"JWT validation failed: {exc}")
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Could not validate credentials",
        )
