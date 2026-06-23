import random
import string

def generate_otp() -> str:
    """Generate a random 6-digit numeric OTP."""
    otp = "".join(random.choices(string.digits, k=6))
    print("OTP generated")
    return otp
