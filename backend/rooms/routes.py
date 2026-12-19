import asyncio
from uuid import uuid4

from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request

from backend.rooms.turn import cloudflare_turn_configured, turn_ice_servers
from backend.security import valid_access_token

router = APIRouter()

rooms: dict[str, list[WebSocket]] = {}


@router.post("/rooms")
async def create_room(request: Request):
    if cloudflare_turn_configured():
        scheme, _, token = request.headers.get("authorization", "").partition(" ")
        if scheme.lower() != "bearer" or not valid_access_token(token):
            raise HTTPException(
                status_code=401,
                detail="Войдите в аккаунт, чтобы создать комнату",
                headers={"WWW-Authenticate": "Bearer"},
            )

    room_id = uuid4().hex

    rooms[room_id] = []

    return {
        "room_id": room_id,
        "invite_link": f"{request.base_url}?room={room_id}"
    }


@router.get("/rooms/{room_id}")
async def get_room(room_id: str):
    if room_id not in rooms:
        raise HTTPException(
            status_code=404,
            detail="Room not found"
        )

    return {
        "room_id": room_id,
        "participants": len(rooms[room_id]),
        "capacity": 2
    }


@router.websocket("/ws/{room_id}")
async def connect_room(websocket: WebSocket, room_id: str):
    if room_id not in rooms:
        await websocket.close(code=1008)
        return

    if len(rooms[room_id]) >= 2:
        await websocket.close(code=1008)
        return

    await websocket.accept()

    if len(rooms[room_id]) >= 2:
        await websocket.close(code=1008)
        return

    participants = rooms[room_id]
    participants.append(websocket)

    try:
        if len(participants) == 2:
            first, second = participants
            first_servers, second_servers = await asyncio.gather(turn_ice_servers(), turn_ice_servers())
            if first in participants and second in participants:
                for participant, ice_servers in ((first, first_servers), (second, second_servers)):
                    if ice_servers:
                        await participant.send_json({"type": "ice-config", "iceServers": ice_servers})
                await first.send_json({"type": "ready"})

        while True:
            data = await websocket.receive_json()

            if not isinstance(data, dict) or data.get("type") in ("ice-config", "ready", "user_left"):
                continue

            if data.get("type") == "chat-message":
                data.setdefault("author", websocket.query_params.get("name", "Собеседник"))


            for participant in participants.copy():
                if participant != websocket:
                    await participant.send_json(data)

    except WebSocketDisconnect:
        pass

    finally:
        if websocket in participants:
            participants.remove(websocket)

        for participant in participants.copy():
            try:
                await participant.send_json({
                    "type": "user_left"
                })
            except (RuntimeError, WebSocketDisconnect):
                pass