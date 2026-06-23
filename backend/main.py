import os
import sys
from fastapi import FastAPI, Request, status, HTTPException, Depends
from fastapi.responses import JSONResponse
import uuid
from database.config import get_db
from api.video import get_current_user_from_token
from database.models import User
from fastapi.middleware.cors import CORSMiddleware
from dotenv import load_dotenv
import uvicorn

# Setup absolute search paths for imports
backend_dir = os.path.dirname(os.path.abspath(__file__))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

# Load environment variables
load_dotenv(os.path.join(backend_dir, ".env"))

from api.auth import router as auth_router
from api.video import router as video_router
from api.history import router as history_router
from api.analytics import router as analytics_router
from api.collections import router as collections_router
from api.reports import router as reports_router

app = FastAPI(
    title="VideoMind AI OTP Authentication Server",
    description="Minimal FastAPI backend supporting email-based OTP sending and verification.",
    version="1.0.0"
)

# CORS configuration
# Allows requests from Vite server running on http://localhost:3000
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"], # Expand CORS to ensure no issues with cross-site requests
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# Include Auth Routes
app.include_router(auth_router)
app.include_router(video_router)
app.include_router(history_router)
app.include_router(analytics_router)
app.include_router(collections_router)
app.include_router(reports_router)

# Startup validation for FFmpeg and FFprobe
@app.on_event("startup")
def validate_ffmpeg_on_startup():
    import shutil
    import logging
    startup_logger = logging.getLogger("main")
    
    ffmpeg_path = shutil.which("ffmpeg")
    ffprobe_path = shutil.which("ffprobe")
    
    if not ffmpeg_path:
        err_msg = "[CRITICAL] FFmpeg was not found in PATH! Audio extraction and Whisper transcription will FAIL. Ensure FFmpeg is installed and added to the environment PATH or placed in the backend/bin/ directory."
        print(err_msg, flush=True)
        startup_logger.error(err_msg)
    else:
        info_msg = f"[INFO] Startup validation: FFmpeg executable found at '{ffmpeg_path}'"
        print(info_msg, flush=True)
        startup_logger.info(info_msg)
        
    if not ffprobe_path:
        err_msg = "[CRITICAL] FFprobe was not found in PATH! Audio extraction and Whisper transcription will FAIL. Ensure FFprobe is installed and added to the environment PATH or placed in the backend/bin/ directory."
        print(err_msg, flush=True)
        startup_logger.error(err_msg)
    else:
        info_msg = f"[INFO] Startup validation: FFprobe executable found at '{ffprobe_path}'"
        print(info_msg, flush=True)
        startup_logger.info(info_msg)

@app.on_event("startup")
def initialize_vector_store():
    import logging
    startup_logger = logging.getLogger("main")
    try:
        from database.config import SessionLocal
        from vector_store.vector_store import VectorStoreManager
        startup_logger.info("[INFO] Startup: Initializing vector store...")
        print("[LOG] Startup: Initializing vector store...", flush=True)
        VectorStoreManager.initialize(SessionLocal)
        startup_logger.info("[INFO] Startup: Vector store initialized successfully.")
        print("[LOG] Startup: Vector store initialized successfully.", flush=True)
    except Exception as e:
        startup_logger.error(f"[ERROR] Startup: Failed to initialize vector store: {e}", exc_info=True)
        print(f"[ERROR] Startup: Failed to initialize vector store: {e}", flush=True)

from api.models import SendOtpRequest
from services.email_service import send_otp_email

@app.post("/api/test-email")
async def test_email(payload: SendOtpRequest):
    email = payload.email
    success = send_otp_email(email, "999999")
    return {"success": True, "message": f"Test email sent to {email}"}

# Custom exception handler for validation errors
@app.exception_handler(Exception)
async def global_exception_handler(request: Request, exc: Exception):
    if isinstance(exc, HTTPException):
        return JSONResponse(
            status_code=exc.status_code,
            content={"detail": exc.detail}
        )
    # Log the full exception for debug visibility
    print(f"[ERROR] Global exception caught: {exc}")
    return JSONResponse(
        status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
        content={"detail": "An unexpected error occurred. Please try again later."}
    )

@app.get("/")
async def health_check():
    return {
        "status": "healthy",
        "service": "VideoMind AI Authentication Backend"
    }
@app.get("/videos/{video_id}/export/pdf")
@app.get("/api/videos/{video_id}/export/pdf")
async def global_export_pdf_alias(
    video_id: uuid.UUID,
    db = Depends(get_db),
    current_user = Depends(get_current_user_from_token)
):
    from api.video import export_video_pdf
    return await export_video_pdf(video_id=video_id, db=db, current_user=current_user)

if __name__ == "__main__":
    # Run the server on port 8000
    uvicorn.run("main:app", host="127.0.0.1", port=8000, reload=True)
