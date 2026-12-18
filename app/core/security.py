import secrets
from datetime import datetime, timezone
from argon2 import PasswordHasher
from argon2.exceptions import VerifyMismatchError, InvalidHashError
from itsdangerous import URLSafeTimedSerializer, BadSignature, SignatureExpired
from fastapi import Request, HTTPException, status, Depends
from app.core.config import settings
from app.models.user import User
from app.core.database import get_db

_hasher = PasswordHasher(time_cost=3, memory_cost=65536, parallelism=2, hash_len=32, salt_len=16)
_serializer = URLSafeTimedSerializer(settings.session_secret or "development-only-secret-change-me", salt="cliche-control-session-v1")

def hash_password(password: str) -> str:
    if len(password) < 12:
        raise ValueError("A senha deve ter pelo menos 12 caracteres.")
    return _hasher.hash(password)

def verify_password(password: str, encoded: str) -> bool:
    try:
        return _hasher.verify(encoded, password)
    except (VerifyMismatchError, InvalidHashError, TypeError):
        return False

def issue_session(user: User) -> str:
    return _serializer.dumps({"uid": user.id, "sv": user.session_version, "nonce": secrets.token_urlsafe(12)})

def read_session(token: str):
    try:
        return _serializer.loads(token, max_age=settings.session_max_age_hours * 3600)
    except (BadSignature, SignatureExpired):
        return None

async def current_user(request: Request, db=Depends(get_db)):
    token = request.cookies.get("ccn_session")
    data = read_session(token) if token else None
    if not data:
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sessão expirada. Entre novamente.")
    user = db.get(User, int(data.get("uid", 0)))
    if not user or not user.active or user.session_version != data.get("sv"):
        raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Sessão inválida.")
    return user

def require_roles(*roles):
    async def dependency(user: User = Depends(current_user)):
        if user.role not in roles and user.role != "admin":
            raise HTTPException(status_code=403, detail="Você não tem permissão para esta operação.")
        return user
    return dependency
