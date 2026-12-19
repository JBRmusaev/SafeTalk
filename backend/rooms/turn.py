import base64
import hashlib
import hmac
import os
import time
from uuid import uuid4


def turn_ice_server() -> dict[str, str | list[str]] | None:
    urls = [
        url.strip()
        for url in os.getenv("TURN_URLS", "").split(",")
        if url.strip().startswith(("turn:", "turns:"))
    ]
    secret = os.getenv("TURN_SHARED_SECRET")
    if not urls or not secret:
        return None

    # coturn TURN REST API: браузеру выдаётся временный пароль, а не общий секрет.
    expires_at = int(time.time()) + 6 * 60 * 60
    username = f"{expires_at}:{uuid4().hex}"
    digest = hmac.new(secret.encode(), username.encode(), hashlib.sha1).digest()
    credential = base64.b64encode(digest).decode("ascii")
    return {"urls": urls, "username": username, "credential": credential}
