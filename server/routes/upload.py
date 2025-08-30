from fastapi import APIRouter, File, UploadFile, Form, Request, HTTPException
import os, uuid, time, json, hmac, hashlib, base64
from dotenv import load_dotenv
load_dotenv(os.path.join(os.path.dirname(__file__), "..", "config", ".env"))
URL_SIGN_SECRET = os.getenv("URL_SIGN_SECRET")
PUBLIC_BASE_URL = os.getenv("PUBLIC_BASE_URL","http://localhost:5555")
UPLOAD_DIR = os.path.join(os.path.dirname(__file__), "..", os.getenv("UPLOAD_DIR","uploads"))
LOG_DIR = os.path.join(os.path.dirname(__file__), "..", os.getenv("LOG_DIR","logs"))
MQTT_BROKER = os.getenv("MQTT_BROKER","192.168.100.13")
MQTT_PORT = int(os.getenv("MQTT_PORT","2222"))
MQTT_USERNAME = os.getenv("MQTT_USERNAME"," redlab") or None
MQTT_PASSWORD = os.getenv("MQTT_PASSWORD", "Erfan_56363436") or None
import paho.mqtt.publish as publish

router = APIRouter()

DEV_FILE = os.path.join(os.path.dirname(__file__), "..", "devices.json")
def load_devices():
    if not os.path.exists(DEV_FILE):
        with open(DEV_FILE, "w") as f:
            json.dump({}, f)
    return json.load(open(DEV_FILE))

def sign_path(path, expiry_seconds=3600):
    expiry = int(time.time()) + expiry_seconds
    msg = f"{path}|{expiry}".encode()
    sig = base64.urlsafe_b64encode(hmac.new(URL_SIGN_SECRET.encode(), msg, hashlib.sha256).digest()).decode()
    return f"{PUBLIC_BASE_URL}{path}?exp={expiry}&sig={sig}"

@router.post("/upload_to_device")
async def upload_to_device(request: Request, file: UploadFile = File(None), target: str = Form(None), session: str = Form(None),
                           copies: int = Form(1), paper: str = Form('A4'), scaling: str = Form('fit'), page_ranges: str = Form('')):
    # If session token provided, verify and set target accordingly
    if session:
        import jwt
        try:
            pl = jwt.decode(session, os.getenv('JWT_SECRET'), algorithms=['HS256'])
        except Exception as e:
            raise HTTPException(status_code=403, detail='invalid session token')
        target = pl.get('device_uuid')
    if not target:
        raise HTTPException(status_code=400, detail='no target specified')
    devices = load_devices()
    if target not in devices:
        raise HTTPException(status_code=404, detail='unknown target')
    # handle file upload or url param
    if file is not None:
        ext = file.filename.rsplit('.',1)[-1] if '.' in file.filename else 'bin'
        safe = uuid.uuid4().hex
        name = f"{safe}.{ext}"
        path = os.path.join(UPLOAD_DIR, name)
        with open(path, 'wb') as out:
            out.write(await file.read())
        public_path = f"/files/{name}"
        file_url = sign_path(public_path, expiry_seconds=3600)
    else:
        form = await request.form()
        file_url = form.get('url')
        if not file_url:
            raise HTTPException(status_code=400, detail='no file or url')
    # build payload
    job_id = f"job_{uuid.uuid4().hex[:12]}"
    payload = {
        "command":"print","job_id":job_id,"url":file_url,"copies":copies,
        "paper":paper,"scaling":scaling,"page_ranges":page_ranges
    }
    topic = f"devices/{target}/commands"
    try:
        publish.single(topic, payload=json.dumps(payload), hostname=MQTT_BROKER, port=MQTT_PORT,
                       auth={'username':MQTT_USERNAME,'password':MQTT_PASSWORD} if MQTT_USERNAME else None)
        sent = True
    except Exception as e:
        sent = False
    # store server log
    devlogdir = os.path.join(LOG_DIR, target); os.makedirs(devlogdir, exist_ok=True)
    with open(os.path.join(devlogdir, f"{job_id}.json"), 'w', encoding='utf-8') as fh:
        json.dump({"timestamp": time.time(), "target": target, "payload": payload, "sent": sent}, fh, indent=2)
    return {"ok": True, "job_id": job_id}

@router.get("/files/{filename}")
def serve_file(filename: str, exp: int = None, sig: str = None):
    if not exp or not sig:
        raise HTTPException(status_code=403, detail='missing signature')
    try:
        exp = int(exp)
    except:
        raise HTTPException(status_code=403, detail='invalid expiry')
    if int(time.time()) > exp:
        raise HTTPException(status_code=403, detail='expired')
    path = f"/files/{filename}|{exp}".encode()
    expected = base64.urlsafe_b64encode(hmac.new(URL_SIGN_SECRET.encode(), path, hashlib.sha256).digest()).decode()
    import hmac as _hmac
    if not _hmac.compare_digest(expected, sig):
        raise HTTPException(status_code=403, detail='invalid signature')
    full = os.path.join(UPLOAD_DIR, filename)
    if not os.path.exists(full):
        raise HTTPException(status_code=404, detail='not found')
    from fastapi.responses import FileResponse
    return FileResponse(full)
