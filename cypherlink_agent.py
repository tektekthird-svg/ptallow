import json
import threading
import time
from pathlib import Path

import requests

import testscript as ts

AGENT_VERSION = "2"
ROOT = Path(__file__).resolve().parent
config = json.loads((ROOT / "cypherlink_agent.json").read_text(encoding="utf-8"))
BASE_URL = config["base_url"].rstrip("/")
OWNER_KEY = config.get("owner_key") or ""
AGENT_ID = config.get("agent_id") or ""
AGENT_TOKEN = config.get("agent_token") or ""
AUTH = {"key": OWNER_KEY, "agent_id": AGENT_ID, "agent_token": AGENT_TOKEN}
active_requests = set()
active_lock = threading.Lock()
session = requests.Session()
session.trust_env = False


def read_otp(request):
    request_id = request["id"]
    try:
        code = ts.get_latest_otp(
            request["phone"],
            after_timestamp=request.get("after_timestamp"),
            exclude_otp=request.get("exclude_otp"),
            max_age_seconds=60,
            wait_seconds=45,
        )
        if code:
            response = session.post(
                BASE_URL + "/api/tools/cypherlink/otp",
                json={**AUTH, "id": request_id, "otp": code},
                timeout=15,
            )
            response.raise_for_status()
            print("OTP forwarded for", request["phone"], flush=True)
    except Exception as exc:
        print("OTP forward error:", exc, flush=True)
    finally:
        with active_lock:
            active_requests.discard(request_id)


def sync():
    phones = ts.get_cypherlink_phones()
    response = session.post(
        BASE_URL + "/api/tools/cypherlink/sync",
        json={**AUTH, "phones": phones},
        timeout=15,
    )
    response.raise_for_status()
    data = response.json()
    if data.get("ok") is False:
        raise RuntimeError(data.get("error") or "Sync rejected")
    for phone, status in (data.get("status_updates") or {}).items():
        ts.mark_cypherlink_status(phone, status)
    for request in data.get("pending") or []:
        request_id = request.get("id")
        if not request_id:
            continue
        with active_lock:
            if request_id in active_requests:
                continue
            active_requests.add(request_id)
        threading.Thread(target=read_otp, args=(request,), daemon=True, name="otp-" + request_id).start()
    print("CypherLink connected | available SIMs:", len(phones), flush=True)


def main():
    ts.ensure_cypherlink_ready()
    print("CypherLink agent running. Keep this window open.", flush=True)
    last_error = 0.0
    last_launch = time.monotonic()
    while True:
        now = time.monotonic()
        if now - last_launch >= 8 and not ts._cypher_process_dir(fresh=True):
            print("CypherLink process missing; relaunching after crash...", flush=True)
            ts.ensure_cypherlink_ready()
            last_launch = time.monotonic()
        try:
            sync()
        except Exception as exc:
            if time.time() - last_error >= 5:
                print("Sync error:", exc, flush=True)
                last_error = time.time()
        time.sleep(1)


if __name__ == "__main__":
    main()
