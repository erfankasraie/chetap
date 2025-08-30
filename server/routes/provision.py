from fastapi import APIRouter, HTTPException
import os, jwt, time, json
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "config", ".env"))
JWT_SECRET = os.getenv("JWT_SECRET")

router = APIRouter()

DEV_FILE = os.path.join(os.path.dirname(__file__), "..", "devices.json")

def load_devices():
    if not os.path.exists(DEV_FILE):
        with open(DEV_FILE, "w") as f:
            json.dump({}, f)
    return json.load(open(DEV_FILE))
def save_devices(d):
    json.dump(d, open(DEV_FILE, "w"), indent=2)

@router.post("/generate")
def generate_token(req: dict):
    device_uuid = req.get("device_uuid")
    d = load_devices()
    if device_uuid not in d:
        raise HTTPException(status_code=404, detail="unknown device")
    payload = {
        "device_uuid": device_uuid,
        "iat": int(time.time()),
        "exp": int(time.time()) + 600
    }
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return {"token": token}

@router.post("/claim")
def claim_token(req: dict):
    token = req.get("token")
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))
    device_uuid = data.get("device_uuid")
    d = load_devices()
    if device_uuid not in d:
        raise HTTPException(status_code=404, detail="unknown device")
    import uuid
    client_secret = uuid.uuid4().hex
    d[device_uuid]['secret'] = client_secret
    save_devices(d)
    return {"ok": True, "device_uuid": device_uuid, "client_secret": client_secret}
