import os

from datetime import datetime, timezone

from dotenv import load_dotenv

from fastapi import HTTPException, status
from fastapi.security import HTTPBearer

from jose import jwt, JWTError
from passlib.context import CryptContext




# ==========================================
# ENVIRONMENT VARIABLES
# ==========================================

BASE_DIR = os.path.dirname(os.path.abspath(__file__))

load_dotenv(os.path.join(BASE_DIR, ".env"))

SECRET_KEY = os.getenv("SECRET_KEY")

if not SECRET_KEY:
    raise RuntimeError(
        "SECRET_KEY is not set. Check your .env file."
    )


# ==========================================
# JWT CONFIGURATION
# ==========================================

ALGORITHM = "HS256"


# ==========================================
# PASSWORD HASHING
# ==========================================

pwd_context = CryptContext(
    schemes=["bcrypt"],
    deprecated="auto"
)


def hash_password(password: str) -> str:

    if len(password.encode("utf-8")) > 72:
        raise ValueError(
            "Password cannot exceed 72 bytes"
        )

    return pwd_context.hash(password)


def verify_password(
    plain_password: str,
    hashed_password: str
) -> bool:

    if len(plain_password.encode("utf-8")) > 72:
        return False

    return pwd_context.verify(
        plain_password,
        hashed_password
    )


# ==========================================
# UTC TIME
# ==========================================

def utcnow() -> datetime:
    """
    Return naive UTC datetime.
    Compatible with MySQL DATETIME.
    """

    return datetime.now(timezone.utc).replace(
        tzinfo=None
    )


# ==========================================
# CREATE JWT ACCESS TOKEN
# ==========================================

def create_access_token(
    data: dict,
    expires_at: datetime
):

    to_encode = data.copy()

    to_encode["exp"] = expires_at

    encoded_token = jwt.encode(
        to_encode,
        SECRET_KEY,
        algorithm=ALGORITHM
    )

    return encoded_token


# ==========================================
# DECODE JWT ACCESS TOKEN
# ==========================================

def decode_access_token(token: str):

    try:

        payload = jwt.decode(
            token,
            SECRET_KEY,
            algorithms=[ALGORITHM]
        )

        return payload

    except JWTError:

        return None


# ==========================================
# BEARER TOKEN SCHEME
# (gives the Authorize popup a single box
#  where you paste the token)
# ==========================================

bearer_scheme = HTTPBearer()


# ==========================================
# UNAUTHORIZED EXCEPTION
# ==========================================

def unauthorized(detail: str = "Invalid or expired token"):

    return HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail=detail,
        headers={
            "WWW-Authenticate": "Bearer"
        }
    )
