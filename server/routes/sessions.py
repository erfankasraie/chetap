from fastapi import APIRouter, Request, HTTPException
import os, jwt, time, json, base64
from dotenv import load_dotenv
import qrcode
from io import BytesIO
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "config", ".env"))
JWT_SECRET = os.getenv("JWT_SECRET")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL","http://localhost:8000")

router = APIRouter()

DEV_FILE = os.path.join(os.path.dirname(__file__), "..", "devices.json")
def load_devices():
    if not os.path.exists(DEV_FILE):
        with open(DEV_FILE, "w") as f:
            json.dump({}, f)
    return json.load(open(DEV_FILE))

def create_session_token(device_uuid, lifetime=300):
    payload = {"device_uuid": device_uuid, "iat": int(time.time()), "exp": int(time.time())+lifetime, "sess": os.urandom(8).hex()}
    token = jwt.encode(payload, JWT_SECRET, algorithm="HS256")
    return token

@router.post("/session")
async def device_request_session(request: Request):
    # expect Authorization: Bearer <client_secret>
    auth = request.headers.get('authorization','')
    if not auth.lower().startswith('bearer '):
        raise HTTPException(status_code=401, detail='missing auth')
    client_secret = auth.split(None,1)[1].strip()
    devices = load_devices()
    device_uuid = None
    for k,v in devices.items():
        if v.get('secret') == client_secret:
            device_uuid = k
            break
    if not device_uuid:
        raise HTTPException(status_code=403, detail='invalid credentials')
    data = await request.json()
    lifetime = int(data.get('lifetime', 300))
    token = create_session_token(device_uuid, lifetime=lifetime)
    upload_url = f"{PUBLIC_BASE_URL}/session_upload?token={token}"
    # generate QR PNG base64
    img = qrcode.make(upload_url)
    buf = BytesIO(); img.save(buf, format='PNG'); buf.seek(0)
    b64 = base64.b64encode(buf.read()).decode()
    return {"ok": True, "upload_url": upload_url, "qr_base64": b64, "token": token}

@router.get("/verify/{token}")
def verify(token: str):
    try:
        data = jwt.decode(token, JWT_SECRET, algorithms=["HS256"])
        return {"ok": True, "data": data}
    except Exception as e:
        raise HTTPException(status_code=400, detail=str(e))

