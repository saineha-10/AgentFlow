import hashlib
import hmac
import secrets
from datetime import datetime, timedelta, timezone
import jwt

def hash_password(password: str) -> str:
    salt = secrets.token_hex(16)
    digest = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()
    return f"{salt}:{digest}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        salt, digest = encoded.split(":")
        value = hashlib.scrypt(password.encode(), salt=bytes.fromhex(salt), n=2**14, r=8, p=1).hex()
        return hmac.compare_digest(value, digest)
    except (ValueError, TypeError):
        return False

def issue_token(user_id: str, secret: str) -> str:
    return jwt.encode({"sub": user_id, "exp": datetime.now(timezone.utc) + timedelta(hours=12), "iat": datetime.now(timezone.utc)}, secret, algorithm="HS256")

def read_token(token: str, secret: str) -> str | None:
    try:
        return jwt.decode(token, secret, algorithms=["HS256"], options={"require": ["sub", "exp"]})["sub"]
    except jwt.PyJWTError:
        return None
