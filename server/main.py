import os
from fastapi import FastAPI, Request
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse
from fastapi.templating import Jinja2Templates
from dotenv import load_dotenv

# load env
load_dotenv(os.path.join(os.path.dirname(__file__), "config", ".env"))

app = FastAPI(title="Easy Print - Print Service")

# CORS (در production محدودش کن)
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# include routes
from routes import devices, provision, upload, sessions
app.include_router(devices.router, prefix="/api/devices", tags=["devices"])
app.include_router(provision.router, prefix="/api/provision", tags=["provision"])
app.include_router(upload.router, prefix="/api", tags=["upload"])
app.include_router(sessions.router, prefix="/api/device", tags=["device_sessions"])

# templates
templates = Jinja2Templates(directory=os.path.join(os.path.dirname(__file__), "templates"))

@app.get("/")
def root():
    return {"ok": True, "service": "Easy Print - Print Service"}

@app.get("/session_upload", response_class=HTMLResponse)
async def session_upload(request: Request, token: str):
    return templates.TemplateResponse(
        "session_upload.html",
        {"request": request, "token_here": token}
    )
