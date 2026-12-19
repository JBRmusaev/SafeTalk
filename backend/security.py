import os
from datetime import datetime, timedelta, timezone

import jwt
from cryptography.exceptions import InvalidKey
from cryptography.hazmat.primitives.kdf.argon2 import Argon2id
from dotenv import load_dotenv

load_dotenv()
SECRET_KEY = os.getenv("SECRET_KEY")
ALGORITHM = "HS256"


def create_access_token(username: str) -> str:
    if not SECRET_KEY:
        raise ValueError("SECRET_KEY не найден в файле .env")
    
    payload = {
        "sub": username,
        "exp": datetime.now(timezone.utc) + timedelta(days=1)
    }
    return jwt.encode(payload, SECRET_KEY, algorithm=ALGORITHM)


def hash_password(password: str) -> str:
    hasher = Argon2id(
        salt=os.urandom(16),
        length=32,
        iterations=2,
        lanes=1,
        memory_cost=19 * 1024,
    )
    return hasher.derive_phc_encoded(password.encode("utf-8"))


def verify_password(plain_password: str, hashed_password: str) -> bool:
    try:
        Argon2id.verify_phc_encoded(plain_password.encode("utf-8"), hashed_password)
    except (InvalidKey, ValueError):
        return False
    return True
