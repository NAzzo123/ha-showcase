#!/usr/bin/env python3
"""Include a Z-Wave (Long Range capable) device with S2 security from the command line.

Starts inclusion on the Z-Wave JS integration, grants the requested security
classes, and answers the DSK PIN prompt - handy when the Home Assistant UI
times out during a slow pairing.

    export HA_URL=https://your-instance.example.com
    export HA_TOKEN=<long-lived access token>
    python zwave_include.py --pin 12345            # 5-digit PIN from the device label
    python zwave_include.py --pin 12345 --dsk 12345-67890-...   # optional, echoed back masked

Put the device in inclusion mode when the script says "listening". The PIN and
DSK come from the label on the device or its box - pass them as arguments, never
hard-code them or commit them.

Security class ids (zwave_js): 0 = S2 Unauthenticated, 1 = S2 Authenticated,
2 = S2 Access Control, 7 = S0 Legacy.
"""
import argparse
import json
import os
import sys
import time

import websocket


def connect():
    base = os.environ["HA_URL"].rstrip("/")
    url = ("wss" if base.startswith("https") else "ws") + "://" + base.split("://", 1)[1] + "/api/websocket"
    for _ in range(15):
        try:
            sock = websocket.create_connection(url, timeout=20)
            sock.recv()
            sock.send(json.dumps({"type": "auth", "access_token": os.environ["HA_TOKEN"]}))
            sock.recv()
            return sock
        except Exception as exc:  # noqa: BLE001
            print("connect retry:", type(exc).__name__, flush=True)
            time.sleep(1)
    sys.exit("could not connect to Home Assistant")


def one_shot(msg):
    sock = connect()
    sock.send(json.dumps(dict(msg, id=1)))
    reply = sock.recv()
    sock.close()
    return reply[:150]


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("--pin", required=True, help="5-digit S2 PIN from the device label")
    ap.add_argument("--dsk", help="full DSK from the label (optional; echoed back masked so you can confirm you scanned the right label)")
    ap.add_argument("--classes", default="0,1", help="comma-separated security classes to grant (default 0,1)")
    ap.add_argument("--timeout", type=int, default=150)
    args = ap.parse_args()
    classes = [int(c) for c in args.classes.split(",")]
    if args.dsk:
        blocks = args.dsk.split("-")
        print("DSK label:", "-".join(["*****"] * (len(blocks) - 1) + blocks[-1:]))

    sock = connect()
    sock.send(json.dumps({"id": 1, "type": "config_entries/get"}))
    entries = json.loads(sock.recv())["result"]
    entry_id = next(e["entry_id"] for e in entries if e["domain"] == "zwave_js")
    # inclusion_strategy 0 = default (S2 when supported)
    sock.send(json.dumps({"id": 2, "type": "zwave_js/add_node", "entry_id": entry_id, "inclusion_strategy": 0}))
    print("listening - put the device in inclusion mode now", flush=True)

    deadline, sock_timeout = time.time() + args.timeout, 5
    sock.settimeout(sock_timeout)
    while time.time() < deadline:
        try:
            msg = json.loads(sock.recv())
        except Exception:  # noqa: BLE001 - recv timeout, keep polling
            continue
        event = (msg.get("event") or {}).get("event") if msg.get("type") == "event" else None
        if event:
            print("event:", event, flush=True)
        if event == "grant security classes":
            print(one_shot({"type": "zwave_js/grant_security_classes", "entry_id": entry_id,
                            "securityClasses": classes, "clientSideAuth": False}))
        elif event == "validate dsk and enter pin":
            print(one_shot({"type": "zwave_js/validate_dsk_and_enter_pin", "entry_id": entry_id, "pin": args.pin}))
        elif event in ("node added", "interview completed"):
            print("done:", event)
            if event == "interview completed":
                break
    sock.close()


if __name__ == "__main__":
    main()
