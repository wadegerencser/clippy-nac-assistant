#!/usr/bin/env python3
"""
Webex Teams → Clippy notifier

Two modes:
  1. Listener mode (default): polls a Webex space for new messages and forwards
     them to Clippy so they pop up on the desktop widget.
  2. Announce mode (--announce): sends a one-shot message to Clippy from the CLI.

Setup:
  1. Create a Webex bot at https://developer.webex.com/my-apps/new/bot
  2. Add the bot to your team space
  3. Get the Room ID:
       curl -H "Authorization: Bearer <TOKEN>" https://webexapis.com/v1/rooms
  4. Set env vars:
       export WEBEX_TOKEN=<bot-token>
       export WEBEX_ROOM_ID=<room-id>

Usage:
    # Listener — polls every 15 s and forwards new Webex messages to Clippy
    WEBEX_TOKEN=xxx WEBEX_ROOM_ID=yyy python3 webex_notify.py

    # One-shot announce to Clippy
    python3 webex_notify.py --announce "Deploy window starts in 5 minutes!"

    # Explicit flags
    python3 webex_notify.py \\
        --token  <bot-token> \\
        --room   <room-id> \\
        --interval 20 \\
        --clippy http://127.0.0.1:5151
"""

import argparse
import os
import sys
import time

import requests

WEBEX_API = "https://webexapis.com/v1"


def _clippy_say(base_url: str, text: str, duration_ms: int = 9000) -> None:
    try:
        r = requests.post(
            f"{base_url.rstrip('/')}/message",
            json={"text": text, "duration": duration_ms},
            timeout=5,
        )
        r.raise_for_status()
    except Exception as exc:
        print(f"[clippy] WARNING — could not reach Clippy: {exc}", file=sys.stderr)


def _latest_message(token: str, room_id: str) -> dict | None:
    headers = {"Authorization": f"Bearer {token}"}
    try:
        r = requests.get(
            f"{WEBEX_API}/messages",
            headers=headers,
            params={"roomId": room_id, "max": 1},
            timeout=10,
        )
        r.raise_for_status()
        items = r.json().get("items", [])
        return items[0] if items else None
    except Exception as exc:
        print(f"[webex] Poll error: {exc}", file=sys.stderr)
        return None


def listen(token: str, room_id: str, clippy_url: str, interval: int) -> None:
    print(f"Listening on Webex room {room_id[:16]}… (interval={interval}s). Ctrl-C to stop.")
    _clippy_say(clippy_url, "Webex listener active!\nForwarding messages to Clippy.", 5000)

    # Seed with current latest so we don't replay history on startup
    last_id: str | None = None
    initial = _latest_message(token, room_id)
    if initial:
        last_id = initial["id"]

    while True:
        time.sleep(interval)
        msg = _latest_message(token, room_id)
        if msg and msg["id"] != last_id:
            last_id = msg["id"]
            sender = msg.get("personEmail", "someone").split("@")[0]
            text = msg.get("text", "").strip()
            if text:
                preview = text[:80] + ("…" if len(text) > 80 else "")
                _clippy_say(clippy_url, f"Webex [{sender}]:\n{preview}", 10000)
                print(f"[webex] {sender}: {preview}")


def main() -> None:
    parser = argparse.ArgumentParser(description="Webex Teams → Clippy notifier")
    parser.add_argument("--token",    default=os.getenv("WEBEX_TOKEN"),   help="Bot access token")
    parser.add_argument("--room",     default=os.getenv("WEBEX_ROOM_ID"), help="Room ID to watch")
    parser.add_argument("--clippy",   default="http://127.0.0.1:5151",    help="Clippy API base URL")
    parser.add_argument("--interval", type=int, default=15,               help="Poll interval (seconds)")
    parser.add_argument("--announce", metavar="TEXT",
                        help="Send a one-shot message to Clippy and exit")
    args = parser.parse_args()

    if args.announce:
        _clippy_say(args.clippy, args.announce)
        print(f"Announced: {args.announce}")
        return

    if not args.token:
        parser.error("--token or WEBEX_TOKEN env var required for listener mode")
    if not args.room:
        parser.error("--room or WEBEX_ROOM_ID env var required for listener mode")

    try:
        listen(args.token, args.room, args.clippy, args.interval)
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
