import os
import sys
import time
import random
import logging

import requests

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s  %(levelname)s  %(message)s",
)
log = logging.getLogger("ping_worker")

HF_URL = os.environ.get("HF_URL", "").rstrip("/")
SECRET_TOKEN = os.environ.get("SECRET_TOKEN", "")

if not HF_URL or not SECRET_TOKEN:
    log.error("Both HF_URL and SECRET_TOKEN environment variables are required.")
    sys.exit(1)


def ping():
    headers = {"Authorization": f"Bearer {SECRET_TOKEN}"}
    delay = random.uniform(1, 50)
    log.info("Sleeping %.1f seconds before ping …", delay)
    time.sleep(delay)

    try:
        # Try GET first, fall back to POST
        resp = requests.get(f"{HF_URL}/ping", headers=headers, timeout=15)
        if resp.status_code == 405:
            resp = requests.post(f"{HF_URL}/ping", headers=headers, timeout=15)
        resp.raise_for_status()
        log.info("Ping OK — %s", resp.text.strip())
    except requests.RequestException as exc:
        log.warning("Ping failed: %s", exc)


if __name__ == "__main__":
    log.info("Ping worker started (target: %s)", HF_URL)

    while True:
        ping()
