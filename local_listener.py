import os
import sys
import json
import time
import asyncio
import logging
import webbrowser
from pathlib import Path

import websockets

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
)
log = logging.getLogger("local_listener")

try:
    from plyer import notification as plyer_notification
except ImportError:
    plyer_notification = None
    log.warning("plyer not available — desktop notifications disabled")


CONFIG_PATH = Path(__file__).parent / "config.json"
WS_URL = os.environ.get("WS_URL", "ws://localhost:8000/ws")


def load_config() -> dict:
    if not CONFIG_PATH.exists():
        return {"target_usernames": []}
    with open(CONFIG_PATH) as f:
        return json.load(f)


def send_desktop_notification(title: str, message: str):
    if plyer_notification is not None:
        try:
            plyer_notification.notify(title=title, message=message, timeout=5)
        except Exception as exc:
            log.warning("Desktop notification failed: %s", exc)


def open_instagram_thread(sender: str, thread_id: str | None):
    if thread_id:
        url = f"https://www.instagram.com/direct/t/{thread_id}/"
    else:
        url = "https://www.instagram.com/direct/inbox/"
    log.info("Opening browser: %s", url)
    webbrowser.open(url)


async def listen():
    config = load_config()
    targets = [u.lower() for u in config.get("target_usernames", [])]

    log.info("Connecting to %s …", WS_URL)

    while True:
        try:
            async with websockets.connect(WS_URL) as ws:
                log.info("Connected.")
                async for raw in ws:
                    try:
                        data = json.loads(raw)
                    except json.JSONDecodeError:
                        continue

                    sender = data.get("sender_username", "")
                    message = data.get("message_text", "")
                    thread_id = data.get("thread_id")

                    if not sender and not message:
                        continue

                    send_desktop_notification(
                        title=f"📩 Instagram — {sender}",
                        message=message[:120],
                    )

                    if sender.lower() in targets:
                        open_instagram_thread(sender, thread_id)
        except (websockets.ConnectionClosed, OSError) as exc:
            log.warning("Disconnected (%s). Reconnecting in 5s …", exc)
            await asyncio.sleep(5)


if __name__ == "__main__":
    try:
        asyncio.run(listen())
    except KeyboardInterrupt:
        log.info("Shutting down.")
