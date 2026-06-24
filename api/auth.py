import os
from datetime import datetime, timedelta, timezone

from fastapi import Depends, HTTPException, Security, status
from fastapi.security import APIKeyHeader, OAuth2PasswordBearer
from jose import JWTError, jwt
from passlib.context import CryptContext

# ── Scheme declarations (auto_error=False → missing header yields None, not 403) ──

api_key_header = APIKeyHeader(name="X-API-Key", auto_error=False)
oauth2_scheme = OAuth2PasswordBearer(tokenUrl="/auth/login", auto_error=False)

pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto")


# ── 1. API-key verifier ────────────────────────────────────────────────────────


def verify_api_key(api_key: str = Security(api_key_header)) -> str:
    """
    Validates the X-API-Key header against the API_KEY_VALID env var.
    Raises 401 if the header is missing or the value does not match.
    Returns the key string on success.
    """
    valid_key = os.getenv("API_KEY_VALID")
    if not api_key or api_key != valid_key:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key",
            headers={"WWW-Authenticate": "ApiKey"},
        )
    return api_key


# ── 2. JWT verifier ────────────────────────────────────────────────────────────


def verify_jwt(token: str = Depends(oauth2_scheme)) -> dict:
    """
    Validates a Bearer JWT from the Authorization header.
    Raises 401 if the header is missing, the signature is invalid, or the
    token is expired.
    Returns the decoded payload dict on success.
    """
    if not token:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )
    secret = os.getenv("JWT_SECRET")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── 3. Token issuer ────────────────────────────────────────────────────────────


def create_access_token(subject: str, expires_minutes: int = 60) -> str:
    """
    Issues an HS256-signed JWT for the given subject.
    Includes an `exp` claim set to now + expires_minutes.
    The signing secret is always read from the JWT_SECRET env var.
    """
    secret = os.getenv("JWT_SECRET")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    expire = datetime.now(timezone.utc) + timedelta(minutes=expires_minutes)
    payload = {
        "sub": subject,
        "exp": expire,
    }
    return jwt.encode(payload, secret, algorithm=algorithm)


# ── 4. JWT-only dependency for admin routes (distinguishes 401 vs 403) ────────


def verify_jwt_admin_scope(
    api_key: str = Security(api_key_header),
    token: str = Depends(oauth2_scheme),
) -> dict:
    """
    Admin routes require a JWT specifically — an API key is a valid
    credential, but not for this scope.

    Contract:
      - No credential at all (no key, no token)        -> 401
      - Valid API key, no token                         -> 403 (wrong scope)
      - Invalid/expired token (with or without API key) -> 401
      - Valid token                                      -> 200, return payload
    """
    valid_key = os.getenv("API_KEY_VALID")
    has_valid_api_key = bool(api_key) and api_key == valid_key

    if not token:
        if has_valid_api_key:
            # Valid credential, but admin scope requires a JWT specifically.
            raise HTTPException(
                status_code=status.HTTP_403_FORBIDDEN,
                detail="API key is valid but lacks admin scope; a JWT is required",
            )
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing bearer token",
            headers={"WWW-Authenticate": "Bearer"},
        )

    secret = os.getenv("JWT_SECRET")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    try:
        payload = jwt.decode(token, secret, algorithms=[algorithm])
        return payload
    except JWTError:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or expired token",
            headers={"WWW-Authenticate": "Bearer"},
        )


# ── 5. Combined OR dependency (used by /extract, /kg/query, /rag/answer) ──────


def api_key_or_jwt(
    api_key: str = Security(api_key_header),
    token: str = Depends(oauth2_scheme),
) -> dict:
    """
    Accepts either a valid X-API-Key OR a valid JWT Bearer token.
    Raises 401 if neither credential is present or valid.
    Returns a dict describing which credential was used:
      {"type": "api_key"} or {"type": "jwt", "payload": {...}}
    """
    secret = os.getenv("JWT_SECRET")
    algorithm = os.getenv("JWT_ALGORITHM", "HS256")
    valid_key = os.getenv("API_KEY_VALID")

    # Try API key first
    if api_key and api_key == valid_key:
        return {"type": "api_key"}

    # Try JWT
    if token:
        try:
            payload = jwt.decode(token, secret, algorithms=[algorithm])
            return {"type": "jwt", "payload": payload}
        except JWTError:
            raise HTTPException(
                status_code=status.HTTP_401_UNAUTHORIZED,
                detail="Invalid or expired token",
                headers={"WWW-Authenticate": "Bearer"},
            )

    # Neither credential present or valid
    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Authentication required: provide X-API-Key or Bearer token",
        headers={"WWW-Authenticate": "Bearer"},
    )
