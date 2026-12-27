"""PII masking utilities for Dellivery RescueAI."""

import re

# Patterns for common PII
PHONE_PATTERN = re.compile(r'(\+91[\-\s]?)?[0-9]{10}')
EMAIL_PATTERN = re.compile(r'[a-zA-Z0-9_.+-]+@[a-zA-Z0-9-]+\.[a-zA-Z0-9-.]+')
PINCODE_PATTERN = re.compile(r'\b\d{6}\b')

def mask_pii(text: str) -> str:
    """Mask PII in the given text."""
    if not text:
        return text

    # Mask phone numbers (keep first 2 and last 2 digits if length is 10+)
    def mask_phone(match):
        phone = match.group(0)
        digits = re.sub(r'\D', '', phone)
        if len(digits) >= 10:
            # Simple mask for the middle digits
            return f"{phone[:3]}******{phone[-2:]}"
        return "*******"

    masked_text = text
    masked_text = PHONE_PATTERN.sub(mask_phone, masked_text)
    masked_text = EMAIL_PATTERN.sub("[EMAIL]", masked_text)
    # Don't mask pincode as it's often needed for delivery,
    # but could be masked if strict PII is required.

    return masked_text

def mask_customer_name(name: str) -> str:
    """Mask customer name."""
    if not name:
        return name
    parts = name.split()
    if len(parts) > 1:
        return f"{parts[0][0]}*** {parts[-1][0]}***"
    return f"{name[0]}***"
