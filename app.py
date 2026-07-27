import os
import json
import asyncio
from typing import Set

from fastapi import FastAPI, WebSocket, WebSocketDisconnect, Depends, HTTPException, Request
from fastapi.responses import PlainTextResponse
from pydantic import BaseModel

app = FastAPI(title="Instagram Webhook Relay")

SECRET_TOKEN = os.environ.get("SECRET_TOKEN", "change-me")

connected_clients: Set[WebSocket] = set()


def verify_token(request: Request):
    auth = request.headers.get("Authorization", "")
    if not auth.startswith("Bearer ") or auth.split(" ", 1)[1] != SECRET_TOKEN:
        raise HTTPException(status_code=401, detail="Invalid or missing token")


class WebhookPayload(BaseModel):
    sender_username: str
    message_text: str
    thread_id: str | None = None


@app.on_event("startup")
async def startup():
    asyncio.create_task(cleanup_stale_connections())


async def cleanup_stale_connections():
    """Periodically prune disconnected clients."""
    while True:
        stale = {ws for ws in connected_clients if ws.client_state.name == "DISCONNECTED"}
        for ws in stale:
            connected_clients.discard(ws)
        await asyncio.sleep(30)


async def broadcast(payload: dict):
    """Send a JSON payload to all connected WebSocket clients."""
    if not connected_clients:
        return
    message = json.dumps(payload)
    dead: list[WebSocket] = []
    for ws in connected_clients:
        try:
            await ws.send_text(message)
        except Exception:
            dead.append(ws)
    for ws in dead:
        connected_clients.discard(ws)


@app.get("/")
async def root():
    return {"status": "running", "endpoints": ["/ping", "/instagram-webhook", "/ws"]}


@app.get("/health")
async def health():
    return {"ok": True, "clients": len(connected_clients)}


@app.get("/ping", response_class=PlainTextResponse)
async def ping_get(_request: Request = Depends(verify_token)):
    return "Im awake"


@app.post("/ping", response_class=PlainTextResponse)
async def ping_post(_request: Request = Depends(verify_token)):
    return "Im awake"


@app.post("/instagram-webhook")
async def instagram_webhook(payload: WebhookPayload):
    data = payload.model_dump()
    await broadcast(data)
    return {"ok": True, "broadcast": len(connected_clients)}


@app.websocket("/ws")
async def websocket_endpoint(ws: WebSocket):
    await ws.accept()
    connected_clients.add(ws)
    try:
        while True:
            await ws.receive_text()
    except WebSocketDisconnect:
        pass
    finally:
        connected_clients.discard(ws)
