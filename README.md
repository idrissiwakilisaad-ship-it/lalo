# Instagram Webhook Relay

Three-component automation that relays Instagram webhook notifications to a local PC via WebSockets and triggers desktop alerts / browser actions.

## Architecture

```
Instagram          Hugging Face Space           Your PC
   │                     │                        │
   ├── webhook POST ────►│  FastAPI backend       │
   │  /instagram-webhook │  broadcasts to WS      │
   │                     ├── WebSocket ───────────►│ local_listener.py
   │                     │  /ws                   │  → desktop notification
   │                     │                        │  → open browser (targeted)
   │                     │                        │
   │          ping_worker.py ◄── /ping ──────────►│
   │          (keep-alive)                        │
```

## Components

| File | Role |
|---|---|
| `app.py` | FastAPI backend – receives webhooks, broadcasts via WebSocket |
| `ping_worker.py` | Keep-alive script – hits `/ping` every 1–50 s |
| `local_listener.py` | Local client – connects to WS, shows notifications, opens browser |

## Setup

### 1. Hugging Face Space

1. Create a new Space at [huggingface.co/spaces](https://huggingface.co/spaces) (Docker / Python).
2. Upload `app.py` and `requirements-backend.txt` (rename to `requirements.txt`).
3. Set Secret: `SECRET_TOKEN` – a shared bearer token.
4. The Space will be available at `https://<your-space>.hf.space`.

### 2. Keep-Alive Worker (GitHub Actions or free server)

```bash
export HF_URL="https://<your-space>.hf.space"
export SECRET_TOKEN="your-shared-token"
pip install -r requirements-worker.txt
python ping_worker.py
```

For **GitHub Actions** create a workflow that runs `ping_worker.py` periodically.

### 3. Local Client

```bash
pip install -r requirements-client.txt

# Point to your Space
export WS_URL="wss://<your-space>.hf.space/ws"

# Edit config.json with the usernames you want to auto-open
python local_listener.py
```

### 4. Wire up the webhook

Configure Instagram (or a mock service) to POST to:

```
https://<your-space>.hf.space/instagram-webhook
```

**Payload format:**

```json
{
  "sender_username": "some_user",
  "message_text": "Hello!",
  "thread_id": "1234567890"
}
```

## Environment Variables

| Variable | Used by | Description |
|---|---|---|
| `SECRET_TOKEN` | `app.py`, `ping_worker.py` | Bearer token for `/ping` auth |
| `HF_URL` | `ping_worker.py` | Base URL of the Hugging Face Space |
| `WS_URL` | `local_listener.py` | WebSocket URL to connect to |
