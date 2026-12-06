"""Tiny Home Assistant WebSocket helper with retries.

Reads connection details from the environment, never from the source:

    export HA_URL="https://your-instance.example.com"   # or http://homeassistant.local:8123
    export HA_TOKEN="<long-lived access token>"

Usage:
    from ha_ws import call
    result = call([{"type": "get_states"}])
    if result: print(len(result[0]["result"]))

`call()` opens one authenticated socket, sends each message with an
auto-incremented id, and returns the list of replies. Remote (cloud) tunnels
sometimes drop the TLS connection mid-handshake, so it retries a few times and
returns None if every attempt failed - always check for None.
"""
import json
import os
import sys
import time

import websocket  # pip install websocket-client


def _ws_url() -> str:
    base = os.environ["HA_URL"].rstrip("/")
    scheme = "wss" if base.startswith("https") else "ws"
    return f"{scheme}://{base.split('://', 1)[1]}/api/websocket"


def call(messages, attempts: int = 8, timeout: int = 20):
    """Send a batch of WebSocket messages and return the replies (or None)."""
    for _ in range(attempts):
        try:
            sock = websocket.create_connection(_ws_url(), timeout=timeout)
            sock.recv()  # auth_required
            sock.send(json.dumps({"type": "auth", "access_token": os.environ["HA_TOKEN"]}))
            if json.loads(sock.recv()).get("type") != "auth_ok":
                raise RuntimeError("authentication failed")
            replies = []
            for i, msg in enumerate(messages, 1):
                msg = dict(msg, id=i)
                sock.send(json.dumps(msg))
                replies.append(json.loads(sock.recv()))
            sock.close()
            return replies
        except Exception as exc:  # noqa: BLE001 - retry on any transport error
            print(f"retry: {type(exc).__name__}", file=sys.stderr)
            time.sleep(2)
    return None


if __name__ == "__main__":
    out = call([{"type": "get_config"}])
    print("connected" if out else "failed")
