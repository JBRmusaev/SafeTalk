from pathlib import Path

from fastapi import FastAPI
from fastapi.responses import FileResponse

from backend.rooms.routes import router as rooms_router

app = FastAPI(title="SafeTalk")

app.include_router(rooms_router)

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"


@app.get("/")
async def home():
    return FileResponse(FRONTEND.parent / "web" / "start-page.html")


@app.get("/session")
async def session():
    return FileResponse(FRONTEND / "rooms.html")