import base64, hashlib, hmac, os, secrets
from datetime import datetime, timedelta, timezone
import jwt
from fastapi import HTTPException, status
from app.core.config import settings

PBKDF2_ITERATIONS = 310_000

def hash_password(password: str) -> str:
    salt=os.urandom(16)
    digest=hashlib.pbkdf2_hmac('sha256', password.encode(), salt, PBKDF2_ITERATIONS)
    return f"pbkdf2_sha256${PBKDF2_ITERATIONS}${base64.b64encode(salt).decode()}${base64.b64encode(digest).decode()}"

def verify_password(password: str, encoded: str) -> bool:
    try:
        algo, iterations, salt_b64, digest_b64 = encoded.split('$',3)
        if algo!='pbkdf2_sha256': return False
        salt=base64.b64decode(salt_b64); expected=base64.b64decode(digest_b64)
        actual=hashlib.pbkdf2_hmac('sha256', password.encode(), salt, int(iterations))
        return hmac.compare_digest(actual, expected)
    except Exception:
        return False

def create_access_token(user_id: int, role: str) -> str:
    now=datetime.now(timezone.utc)
    return jwt.encode({'sub':str(user_id),'role':role,'type':'access','iat':now,'exp':now+timedelta(minutes=settings.access_token_minutes)}, settings.jwt_secret, algorithm='HS256')

def new_refresh_token() -> tuple[str,str,datetime]:
    raw=secrets.token_urlsafe(48)
    hashed=hashlib.sha256(raw.encode()).hexdigest()
    expires=datetime.now(timezone.utc).replace(tzinfo=None)+timedelta(days=settings.refresh_token_days)
    return raw, hashed, expires

def decode_access_token(token: str) -> dict:
    try:
        payload=jwt.decode(token, settings.jwt_secret, algorithms=['HS256'])
        if payload.get('type')!='access': raise ValueError('wrong token type')
        return payload
    except Exception:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail='Invalid or expired token')
