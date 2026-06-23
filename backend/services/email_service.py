import os
import requests
from fastapi import HTTPException, status

# Load and verify RESEND_API_KEY
api_key = os.getenv("RESEND_API_KEY")
if not api_key or not api_key.strip():
    raise RuntimeError("RESEND_API_KEY is missing from environment or empty. Please set it in backend/.env")

print("Resend initialized")

def send_otp_email(to_email: str, otp: str) -> bool:
    """
    Sends the OTP code to the target email using the Resend HTTP API.
    Fails with a clear error if RESEND_API_KEY is missing.
    No simulation fallback mode is allowed.
    """
    # Clean email input
    to_email = to_email.strip().lower()
    resend_from = os.getenv("RESEND_FROM_EMAIL", "onboarding@resend.dev")

    print("Email sending started")

    try:
        response = requests.post(
            "https://api.resend.com/emails",
            headers={
                "Authorization": f"Bearer {api_key}",
                "Content-Type": "application/json",
            },
            json={
                "from": resend_from,
                "to": to_email,
                "subject": "VideoMind AI Verification Code",
                "html": f"""
                <div style="font-family: sans-serif; max-width: 600px; margin: auto; padding: 24px; border: 1px solid #e2e8f0; border-radius: 12px; background-color: #ffffff;">
                    <h2 style="font-size: 20px; font-weight: 600; color: #1e293b; margin-bottom: 12px;">VideoMind AI Verification Code</h2>
                    <p style="color: #64748b; font-size: 14px; line-height: 1.5; margin-bottom: 24px;">Your verification code is:</p>
                    <div style="background-color: #f8fafc; border: 1px solid #e2e8f0; border-radius: 8px; padding: 16px; text-align: center; margin-bottom: 24px;">
                        <span style="font-size: 32px; font-weight: 700; letter-spacing: 4px; color: #4F46E5;">{otp}</span>
                    </div>
                    <p style="color: #64748b; font-size: 13px; line-height: 1.5;">This code expires in 5 minutes.</p>
                </div>
                """
            },
            timeout=10
        )

        if response.status_code in [200, 201]:
            print("Email sending successful")
            return True
        else:
            print("Email sending failed")
            print(f"[ERROR] Resend API returned status {response.status_code}: {response.text}")
            try:
                error_data = response.json()
                error_message = error_data.get("message", response.text)
            except Exception:
                error_message = response.text
            
            raise HTTPException(
                status_code=status.HTTP_502_BAD_GATEWAY,
                detail=f"Failed to send email via Resend: {error_message}"
            )
    except requests.RequestException as e:
        print("Email sending failed")
        print(f"[ERROR] Exception occurred connecting to Resend: {e}")
        raise HTTPException(
            status_code=status.HTTP_503_SERVICE_UNAVAILABLE,
            detail=f"Resend service connection error: {str(e)}"
        )


