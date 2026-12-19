from pathlib import Path
from fastapi.responses import FileResponse
from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field
from backend.security import create_access_token
import database.db_service as db_service
import backend.security as security
from backend.rooms.routes import router as rooms_router


app = FastAPI(title="SafeTalk API")

# Разрешаем запросы с фронтенда (на этапе разработки разрешаем все источники)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Подключаем маршруты комнат и WebSocket (/rooms и /ws/{room_id})
app.include_router(rooms_router)
# путь к папке проекта
BASE_DIR = Path(__file__).resolve().parent.parent
FRONTEND_DIR = BASE_DIR / "frontend"


@app.get("/")
async def home():
    return FileResponse(FRONTEND_DIR / "start-page.html")


@app.get("/session")
async def session():
    return FileResponse(FRONTEND_DIR / "rooms.html")


@app.get("/assets/{filename}", include_in_schema=False)
async def media_script(filename: str):
    if filename not in {"media-relay.js", "relay-audio.js"}:
        raise HTTPException(status_code=404)
    return FileResponse(FRONTEND_DIR / filename, media_type="text/javascript")


class AuthValidator(BaseModel):
    username: str = Field(min_length=3, max_length=16)
    password: str = Field(min_length=6, max_length=24)

# Запрос на регистрацию
@app.post("/register")
def register(data: AuthValidator):
    hashed_password = security.hash_password(data.password)
    user = db_service.add_user(data.username, hashed_password)

    if user is None:
        raise HTTPException(status_code=400,
                            detail="Этот логин уже занят")

    token = create_access_token(user.username)
    return {"access_token": token, "username": user.username}


# Запрос на логин
@app.post("/login")
def login(data: AuthValidator):
    user = db_service.get_user(data.username)

    if user is None or not security.verify_password(data.password, user.password_hash):
        raise HTTPException(status_code=400,
                           detail="Неверный логин или пароль")

    token = create_access_token(user.username)
    return {"access_token": token, "username": user.username}
    