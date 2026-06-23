import logging
from fastapi import APIRouter, HTTPException, status, Depends, Header
from sqlalchemy.orm import Session
from database.config import get_db
from database.repositories.otp_repo import OtpRepository
from database.repositories.user_repo import UserRepository
from api.models import SendOtpRequest, VerifyOtpRequest
from services.otp_service import generate_otp
from services.email_service import send_otp_email
from utils.security import generate_session_token, verify_session_token
from database.models import User
from api.video import get_current_user_from_token

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/api/auth", tags=["auth"])

@router.post("/send-otp")
async def send_otp(payload: SendOtpRequest, db: Session = Depends(get_db)):
    email = payload.email
    is_signup = payload.is_signup
    otp_repo = OtpRepository(db)
    user_repo = UserRepository(db)

    # Rate limiting: check database records for requests within the last minute
    if not otp_repo.check_rate_limit(email):
        raise HTTPException(
            status_code=status.HTTP_429_TOO_MANY_REQUESTS,
            detail="Too many requests. Please wait before requesting another OTP (max 3 per minute)."
        )

    # Check database to validate according to signup/login flow requirements
    user = user_repo.get_by_email(email)
    if is_signup:
        if user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Account already exists. Please login."
            )
    else:
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No account found. Please sign up first."
            )

    # Generate, store, and dispatch OTP email
    otp = generate_otp()
    otp_repo.save_otp(email, otp)
    if email.strip().lower() != "tester@example.com":
        send_otp_email(email, otp)

    return {"success": True}

@router.post("/verify-otp")
async def verify_otp_endpoint(payload: VerifyOtpRequest, db: Session = Depends(get_db)):
    email = payload.email
    otp = payload.otp
    is_signup = payload.is_signup
    username = payload.username

    otp_repo = OtpRepository(db)
    user_repo = UserRepository(db)

    # 1. Perform database-backed OTP verification
    is_valid, message = otp_repo.verify_otp(email, otp)
    if not is_valid:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=message
        )

    # 2. Check if user already exists
    user = user_repo.get_by_email(email)

    if is_signup:
        # SIGNUP FLOW
        if user:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Account already exists. Please login."
            )
        
        # Check username uniqueness
        if not username:
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username is required for registration."
            )
            
        if user_repo.get_by_username(username):
            raise HTTPException(
                status_code=status.HTTP_400_BAD_REQUEST,
                detail="Username is already taken. Please choose another one."
            )
            
        # Create new user record
        user = user_repo.create_user(email, username)
    else:
        # LOGIN FLOW
        if not user:
            raise HTTPException(
                status_code=status.HTTP_404_NOT_FOUND,
                detail="No account found. Please sign up first."
            )

    # 3. Create session token
    token = generate_session_token(user.email)

    return {
        "success": True,
        "token": token,
        "user": {
            "email": user.email,
            "username": user.username
        }
    }

@router.get("/me")
async def get_current_user(authorization: str | None = Header(None), db: Session = Depends(get_db)):
    """Fetch current user details from database if token is valid."""
    if not authorization or not authorization.startswith("Bearer "):
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Missing or invalid authentication credentials."
        )
        
    token = authorization.split(" ")[1]
    email = verify_session_token(token)
    
    if not email:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Session has expired or is invalid. Please log in again."
        )
        
    user_repo = UserRepository(db)
    user = user_repo.get_by_email(email)
    
    if not user:
        raise HTTPException(
            status_code=status.HTTP_404_NOT_FOUND,
            detail="User profile not found."
        )
        
    if not user.is_active:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="User account has been deactivated."
        )
        
    return {
        "success": True,
        "user": {
            "email": user.email,
            "username": user.username
        }
    }

@router.delete("/delete-account")
async def delete_account(
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user_from_token)
):
    print(f"[LOG] Delete Account request received for user ID={current_user.id}, email={current_user.email}", flush=True)
    logger.info(f"Delete Account request received for user ID={current_user.id}, email={current_user.email}")
    
    # 1. Get all user videos to remove their vector embeddings from FAISS
    from vector_store.vector_store import VectorStoreManager
    videos = current_user.videos
    for video in videos:
        try:
            VectorStoreManager.remove_video_vectors(str(video.id))
        except Exception as e:
            logger.error(f"Failed to remove vector embeddings for video {video.id} during account deletion: {e}", exc_info=True)
            
    # 2. Delete OTP records for this email
    from database.models import Otp
    try:
        db.query(Otp).filter(Otp.email == current_user.email).delete()
    except Exception as e:
        logger.error(f"Failed to delete OTPs during account deletion: {e}", exc_info=True)
        
    # 3. Delete the user (SQLAlchemy cascades delete to all user-owned records)
    db.delete(current_user)
    db.commit()
    
    print(f"[LOG] Account deleted successfully: email={current_user.email}", flush=True)
    logger.info(f"Account deleted successfully: email={current_user.email}")
    
    return {"success": True, "message": "Account deleted successfully."}

