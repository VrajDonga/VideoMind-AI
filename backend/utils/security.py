import hmac
import hashlib
import base64
import time
import os

# Secure secret key from environment or default local fallback
SECRET_KEY = os.getenv("JWT_SECRET_KEY", "videomind_secret_session_key_129847129")

def generate_session_token(email: str) -> str:
    """Generate a securely signed session token for the given email."""
    # Append a timestamp to allow token expiration verification
    timestamp = str(int(time.time()))
    payload = f"{email}:{timestamp}"
    payload_bytes = payload.encode('utf-8')
    signature = hmac.new(SECRET_KEY.encode('utf-8'), payload_bytes, hashlib.sha256).hexdigest()
    token_str = f"{payload}:{signature}"
    return base64.b64encode(token_str.encode('utf-8')).decode('utf-8')

def verify_session_token(token: str) -> str | None:
    """
    Verify the session token signature and check expiration (7 days).
    Returns the email if valid, or None if invalid or expired.
    """
    try:
        token_str = base64.b64decode(token.encode('utf-8')).decode('utf-8')
        parts = token_str.split(":")
        if len(parts) != 3:
            return None
        email, timestamp_str, signature = parts
        timestamp = int(timestamp_str)
        
        # Check expiration (7 days = 604800 seconds)
        if time.time() - timestamp > 604800:
            return None
            
        # Recreate payload and check signature
        payload = f"{email}:{timestamp_str}"
        expected_signature = hmac.new(
            SECRET_KEY.encode('utf-8'),
            payload.encode('utf-8'),
            hashlib.sha256
        ).hexdigest()
        
        if hmac.compare_digest(signature, expected_signature):
            return email
    except Exception:
        pass
    return None
