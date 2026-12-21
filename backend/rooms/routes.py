from fastapi import APIRouter, WebSocket, WebSocketDisconnect, HTTPException, Request
import json
from time import monotonic
from uuid import uuid4

router = APIRouter()

rooms: dict[str, list[WebSocket]] = {}
relay_rooms: set[str] = set()


class VideoBudget:
    rate = 200 * 1024
    burst = 64 * 1024

    def __init__(self):
        self.credit = self.burst
        self.updated_at = monotonic()

    def allows(self, packet_size: int, now: float) -> bool:
        self.credit = min(self.burst, self.credit + (now - self.updated_at) * self.rate)
        self.updated_at = now
        if packet_size > self.credit:
            return False
        self.credit -= packet_size
        return True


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

    if len(rooms[room_id]) >= 2:
        await websocket.close(code=1008)
        return

    participants = rooms[room_id]
    participants.append(websocket)

    try:
        if len(participants) == 2:
            await participants[0].send_json({
                "type": "ready"
            })

        audio_window_start = monotonic()
        audio_bytes = 0
        video_budget = VideoBudget()

        while True:
            event = await websocket.receive()
            if event["type"] == "websocket.disconnect":
                break

            packet = event.get("bytes")
            if packet is not None:
                if room_id not in relay_rooms or len(participants) != 2:
                    continue

                audio = len(packet) == 641 and packet[0] == 1
                video = 4 <= len(packet) <= 64 * 1024 and packet[:3] == b"\x02\xff\xd8"
                if audio:
                    now = monotonic()
                    if now - audio_window_start >= 1:
                        audio_window_start, audio_bytes = now, 0
                    audio_bytes += len(packet)
                    if audio_bytes > 48 * 1024:
                        continue
                elif not video or not video_budget.allows(len(packet), monotonic()):
                    continue

                for participant in participants.copy():
                    if participant != websocket:
                        await participant.send_bytes(packet)
                continue

            try:
                data = json.loads(event.get("text") or "")
            except ValueError:
                continue
            if not isinstance(data, dict):
                continue

            message_type = data.get("type")
            if message_type == "media-relay-request":
                if len(participants) == 2 and room_id not in relay_rooms:
                    relay_rooms.add(room_id)
                    for participant in participants.copy():
                        await participant.send_json({"type": "media-relay-start"})
                continue

            if message_type in ("ready", "user_left", "media-relay-start"):
                continue
            if message_type == "media-relay-video-off" and room_id not in relay_rooms:
                continue

            if message_type == "chat-message":
                data.setdefault("author", websocket.query_params.get("name", "Собеседник"))


            for participant in participants.copy():
                if participant != websocket:
                    await participant.send_json(data)

    except (WebSocketDisconnect, RuntimeError):
        pass

    finally:
        relay_rooms.discard(room_id)
        if websocket in participants:
            participants.remove(websocket)

        for participant in participants.copy():
            try:
                await participant.send_json({
                    "type": "user_left"
                })
            except (RuntimeError, WebSocketDisconnect):
                pass
