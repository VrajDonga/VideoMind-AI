import re

EMAIL_REGEX = r"^[^\s@]+@[^\s@]+\.[^\s@]+$"

def is_valid_email(email: str) -> bool:
    """Validate that the given email matches a standard format pattern."""
    return bool(re.match(EMAIL_REGEX, email))
