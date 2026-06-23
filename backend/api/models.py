import re
from pydantic import BaseModel, field_validator
from utils.validators import is_valid_email

class SendOtpRequest(BaseModel):
    email: str
    is_signup: bool = False

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        cleaned_value = value.strip().lower()
        if not cleaned_value:
            raise ValueError("Email address cannot be empty.")
        if not is_valid_email(cleaned_value):
            raise ValueError("Please provide a valid email format.")
        return cleaned_value

class VerifyOtpRequest(BaseModel):
    email: str
    otp: str
    is_signup: bool = False
    username: str | None = None

    @field_validator("email")
    @classmethod
    def validate_email_format(cls, value: str) -> str:
        cleaned_value = value.strip().lower()
        if not cleaned_value:
            raise ValueError("Email address cannot be empty.")
        if not is_valid_email(cleaned_value):
            raise ValueError("Please provide a valid email format.")
        return cleaned_value

    @field_validator("otp")
    @classmethod
    def validate_otp_format(cls, value: str) -> str:
        cleaned_value = value.strip()
        if not cleaned_value:
            raise ValueError("OTP cannot be empty.")
        if not re.match(r"^\d{6}$", cleaned_value):
            raise ValueError("OTP must be exactly 6 digits.")
        return cleaned_value

class ProcessVideoRequest(BaseModel):
    url: str
    reprocess: bool = False

class ChatRequest(BaseModel):
    question: str

class CompareVideosRequest(BaseModel):
    video_urls: list[str]
    question: str

