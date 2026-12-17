import jwt
from dotenv import load_dotenv
import os
from datetime import datetime, timedelta, timezone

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


def hash_password(password: str):
    return password

def verify_password(plain_password: str, hashed_password: str):
    return plain_password == hashed_password
