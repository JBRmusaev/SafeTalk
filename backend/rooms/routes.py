from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request
from uuid import uuid4

router = APIRouter()

rooms: dict[str, list[WebSocket]] = {}


@router.post("/rooms")
async def create_room(request: Request):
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
    participants = rooms[room_id]
    participants.append(websocket)

    try:
        while True:
            data = await websocket.receive_json()

            # Когда второй клиент полностью готов (камера + onmessage настроены), запускаем звонок
            if data.get("type") == "client-ready":
                if len(participants) == 2:
                    await participants[0].send_json({"type": "ready"})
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
                await participant.send_json({"type": "user_left"})
            except (RuntimeError, WebSocketDisconnect):
                pass
