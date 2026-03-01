"""JWT and password hashing utilities.

Implements RS256 JWT tokens and bcrypt password hashing.
Private keys are read from files specified in config — never hardcoded.
"""

import hashlib
import uuid
from datetime import datetime, timedelta, timezone

from jose import JWTError, jwt
from passlib.context import CryptContext

# bcrypt with cost factor 12 per spec
_pwd_context = CryptContext(schemes=["bcrypt"], deprecated="auto", bcrypt__rounds=12)


def hash_password(password: str) -> str:
    """Hash a plaintext password using bcrypt.

    Args:
        password: Plaintext password.

    Returns:
        Bcrypt hash string.
    """
    return _pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    """Verify a plaintext password against a bcrypt hash.

    Args:
        plain: Plaintext password to check.
        hashed: Stored bcrypt hash.

    Returns:
        True if password matches, False otherwise.
    """
    return _pwd_context.verify(plain, hashed)


def create_access_token(
    user_id: uuid.UUID,
    private_key: str,
    expire_minutes: int = 15,
    role: str = "user",
) -> str:
    """Create a signed JWT access token using RS256.

    Args:
        user_id: User UUID to embed as subject claim.
        private_key: PEM-encoded RSA private key string.
        expire_minutes: Token TTL in minutes.
        role: User role for authorization checks.

    Returns:
        Encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "role": role,
        "type": "access",
        "iat": now,
        "exp": now + timedelta(minutes=expire_minutes),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, private_key, algorithm="RS256")


def create_refresh_token(
    user_id: uuid.UUID,
    private_key: str,
    expire_days: int = 30,
) -> str:
    """Create a signed JWT refresh token using RS256.

    Args:
        user_id: User UUID to embed as subject claim.
        private_key: PEM-encoded RSA private key string.
        expire_days: Token TTL in days.

    Returns:
        Encoded JWT string.
    """
    now = datetime.now(timezone.utc)
    payload = {
        "sub": str(user_id),
        "type": "refresh",
        "iat": now,
        "exp": now + timedelta(days=expire_days),
        "jti": str(uuid.uuid4()),
    }
    return jwt.encode(payload, private_key, algorithm="RS256")


def decode_token(token: str, public_key: str) -> dict[str, object]:
    """Decode and verify a JWT token using the public key.

    Args:
        token: Encoded JWT string.
        public_key: PEM-encoded RSA public key string.

    Returns:
        Decoded token payload as a dict.

    Raises:
        JWTError: If token is invalid, expired, or signature fails.
    """
    return jwt.decode(token, public_key, algorithms=["RS256"])


def hash_token(token: str) -> str:
    """Hash a refresh token for database storage using SHA-256.

    Per spec: refresh tokens are never stored in plain text.

    Args:
        token: Raw JWT refresh token string.

    Returns:
        SHA-256 hex digest of the token.
    """
    return hashlib.sha256(token.encode("utf-8")).hexdigest()


def hash_phone(phone: str) -> str:
    """Hash a phone number for dedup-only storage.

    Args:
        phone: Raw phone number string.

    Returns:
        SHA-256 hex digest.
    """
    return hashlib.sha256(phone.encode("utf-8")).hexdigest()
