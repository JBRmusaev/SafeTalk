from pathlib import Path

from fastapi import FastAPI
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse

from backend.rooms.routes import router as rooms_router

app = FastAPI(title="SafeTalk")

app.include_router(rooms_router)

FRONTEND = Path(__file__).resolve().parent.parent / "frontend"

app.mount(
    "/static",
    StaticFiles(directory=FRONTEND),
    name="static"
)


@app.get("/")
async def home():
    return FileResponse(FRONTEND / "index.html")