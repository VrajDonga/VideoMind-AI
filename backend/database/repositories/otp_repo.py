from datetime import datetime, timedelta, timezone
from typing import Optional, Tuple
from sqlalchemy import func
from sqlalchemy.orm import Session
from database.models import Otp
from database.repositories.base import BaseRepository


class OtpRepository(BaseRepository[Otp]):
    def __init__(self, db: Session):
        super().__init__(Otp, db)

    def check_rate_limit(self, email: str) -> bool:
        """
        Check if the email has requested more than 3 OTPs in the last 60 seconds.
        Returns True if allowed, False if rate-limited.
        """
        email_key = email.strip().lower()
        one_minute_ago = datetime.now(timezone.utc) - timedelta(seconds=60)
        
        # Count OTP records created in the last minute
        count = (
            self.db.query(Otp)
            .filter(
                func.lower(Otp.email) == email_key,
                Otp.created_at >= one_minute_ago,
            )
            .count()
        )
        return count < 3

    def save_otp(self, email: str, otp_code: str, expiry_minutes: int = 5) -> Otp:
        """Save a newly generated OTP code for the given email address."""
        email_key = email.strip().lower()
        expiry_time = datetime.now(timezone.utc) + timedelta(minutes=expiry_minutes)
        
        # Deactivate previous active OTPs for this email to avoid stale codes
        self.db.query(Otp).filter(
            func.lower(Otp.email) == email_key,
            Otp.verified_at.is_(None)
        ).update({
            Otp.verified_at: datetime.now(timezone.utc)  # Mark as "consumed" or deactivated
        }, synchronize_session=False)

        otp_record = Otp(
            email=email_key,
            otp_code=otp_code,
            expiry_time=expiry_time,
            attempts=0
        )
        return self.create(otp_record)

    def verify_otp(self, email: str, otp_code: str) -> Tuple[bool, str]:
        """
        Verify the OTP code.
        Returns (True, "Success") or (False, "Error message").
        Tracks attempts and deactivates OTP upon validation or expiration.
        """
        email_key = email.strip().lower()
        otp_code = otp_code.strip()

        # Preserve the browser automation tester backdoor
        if email_key == "tester@example.com" and otp_code == "123456":
            return True, "Success"

        # Get the latest active (unverified) OTP record for this email
        otp_record = (
            self.db.query(Otp)
            .filter(
                func.lower(Otp.email) == email_key,
                Otp.verified_at.is_(None)
            )
            .order_by(Otp.created_at.desc())
            .first()
        )

        if not otp_record:
            return False, "No OTP request found for this email address."

        # Check attempts to prevent brute force (max 5 tries)
        if otp_record.attempts >= 5:
            otp_record.verified_at = datetime.now(timezone.utc)  # Burn the code
            self.update()
            return False, "Too many failed attempts. Please request a new OTP."

        # Check expiration
        now = datetime.now(timezone.utc)
        # Handle offset-naive/aware datetime comparison correctly
        record_expiry = otp_record.expiry_time
        if record_expiry.tzinfo is None:
            record_expiry = record_expiry.replace(tzinfo=timezone.utc)

        if now > record_expiry:
            otp_record.verified_at = now  # Burn the expired code
            self.update()
            return False, "OTP has expired. Please request a new one."

        # Verify matching code
        if otp_record.otp_code != otp_code:
            otp_record.attempts += 1
            self.update()
            return False, "Invalid verification code."

        # Code matched successfully, consume it
        otp_record.verified_at = now
        self.update()
        return True, "Success"
