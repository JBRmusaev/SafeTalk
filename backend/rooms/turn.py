import asyncio
import base64
import hashlib
import hmac
import http.client
import json
import logging
import os
import re
import time
from uuid import uuid4


logger = logging.getLogger(__name__)
TURN_CREDENTIAL_TTL = 6 * 60 * 60
IceServer = dict[str, str | list[str]]


def cloudflare_turn_configured() -> bool:
    return bool(os.getenv("CLOUDFLARE_TURN_KEY_ID") or os.getenv("CLOUDFLARE_TURN_KEY_SECRET"))


def cloudflare_ice_servers() -> list[IceServer]:
    key_id = os.getenv("CLOUDFLARE_TURN_KEY_ID", "").strip()
    key_secret = os.getenv("CLOUDFLARE_TURN_KEY_SECRET", "").strip()
    if not key_secret or not re.fullmatch(r"[a-zA-Z0-9_-]+", key_id):
        logger.warning("Cloudflare TURN key ID or secret is missing or invalid")
        return []

    connection = http.client.HTTPSConnection("rtc.live.cloudflare.com", timeout=4)
    try:
        connection.request(
            "POST",
            f"/v1/turn/keys/{key_id}/credentials/generate-ice-servers",
            body=json.dumps({"ttl": TURN_CREDENTIAL_TTL}),
            headers={"Authorization": f"Bearer {key_secret}", "Content-Type": "application/json"},
        )
        with connection.getresponse() as response:
            if response.status != 201:
                logger.warning("Cloudflare TURN credentials request returned HTTP %s", response.status)
                return []
            payload = json.load(response)
    except (OSError, ValueError, http.client.HTTPException):
        logger.warning("Cloudflare TURN credentials request failed")
        return []
    finally:
        connection.close()

    ice_servers = payload.get("iceServers") if isinstance(payload, dict) else None
    if isinstance(ice_servers, list):
        turn_servers: list[IceServer] = []
        # The browser already has STUN servers. Forward just the temporary TURN credentials.
        for server in ice_servers:
            if not isinstance(server, dict):
                continue
            username, credential = server.get("username"), server.get("credential")
            urls = server.get("urls")
            if not isinstance(username, str) or not username or not isinstance(credential, str) or not credential:
                continue
            if not isinstance(urls, list):
                continue
            urls = [url for url in urls if isinstance(url, str) and url.startswith(("turn:", "turns:"))]
            if urls:
                turn_servers.append({"urls": urls, "username": username, "credential": credential})

        if turn_servers:
            return turn_servers

    logger.warning("Cloudflare response did not contain TURN servers")
    return []


async def turn_ice_servers() -> list[IceServer]:
    if cloudflare_turn_configured():
        servers = await asyncio.to_thread(cloudflare_ice_servers)
        if servers:
            return servers

    server = turn_ice_server()
    return [server] if server else []


def turn_ice_server() -> IceServer | None:
    urls = [
        url.strip()
        for url in os.getenv("TURN_URLS", "").split(",")
        if url.strip().startswith(("turn:", "turns:"))
    ]
    secret = os.getenv("TURN_SHARED_SECRET")
    if not urls or not secret:
        return None

    # coturn TURN REST API: браузеру выдаётся временный пароль, а не общий секрет.
    expires_at = int(time.time()) + TURN_CREDENTIAL_TTL
    username = f"{expires_at}:{uuid4().hex}"
    digest = hmac.new(secret.encode(), username.encode(), hashlib.sha1).digest()
    credential = base64.b64encode(digest).decode("ascii")
    return {"urls": urls, "username": username, "credential": credential}
