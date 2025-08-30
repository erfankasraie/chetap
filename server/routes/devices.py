from fastapi import APIRouter
import os, json, uuid
router = APIRouter()

DEV_FILE = os.path.join(os.path.dirname(__file__), "..", "devices.json")

def load_devices():
    if not os.path.exists(DEV_FILE):
        with open(DEV_FILE, "w") as f:
            json.dump({}, f)
    return json.load(open(DEV_FILE))
def save_devices(d):
    json.dump(d, open(DEV_FILE, "w"), indent=2)

@router.get("/")
def list_devices():
    d = load_devices()
    out = []
    for k,v in d.items():
        out.append({
            "uuid": v.get("uuid"),
            "name": v.get("name"),
            "latitude": v.get("latitude"),
            "longitude": v.get("longitude"),
            "status": v.get("status","offline")
        })
    return out

@router.post("/create")
def create_device(payload: dict):
    d = load_devices()
    dev_uuid = str(uuid.uuid4())
    secret = uuid.uuid4().hex
    d[dev_uuid] = {
        "uuid": dev_uuid,
        "name": payload.get("name","Device"),
        "latitude": payload.get("latitude"),
        "longitude": payload.get("longitude"),
        "status": "offline",
        "secret": secret
    }
    save_devices(d)
    return {"ok": True, "device_uuid": dev_uuid, "secret": secret}
