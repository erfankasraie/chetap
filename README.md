

Easy Print - Full Project (FastAPI server + device clients)

Structure:
- server/: FastAPI print service (config in server/config/.env)
- clients/: sample device clients and QR helper
- common/: shared utilities

Quickstart (local testing):
1) Server:
   cd server
   pip install -r requirements.txt
   uvicorn main:app --reload --host 0.0.0.0 --port 8000

2) Create a device:
   curl -X POST -H 'Content-Type: application/json' -d '{"name":"PR1","latitude":35.7,"longitude":51.4}' http://localhost:8000/api/devices/create

3) Generate provisioning token (admin):
   curl -X POST -H 'Content-Type: application/json' -d '{"device_uuid":"<uuid>"}' http://localhost:8000/api/provision/generate

4) On device: claim token with clients/provision_client/provision_client.py
   (This produces device_credentials.json with client_secret)

5) On device: run clients/device_qr/device_qr.py to request session QR and display it.

6) Scan QR with phone -> opens /session_upload?token=... (you need to host that page on server A or server B).
   The upload form posts to /api/upload_to_device with the session token; server sends MQTT commands to the device.

Security notes:
- Replace JWT_SECRET and URL_SIGN_SECRET in server/config/.env before production.
- Use TLS (HTTPS) and secure MQTT (TLS + auth).
- Move devices.json to a real DB (Postgres) for production.
- Protect admin endpoints (basic auth / token).

