"""Prepaid, RTO and address helpers: parsing, and writes verified by read-back."""

import logging
import re
from typing import Dict

from app.api.tms import SandboxTMSClient

logger = logging.getLogger(__name__)

# Explicit requests to stop messages. "stop wasting my time" is not one.
OPT_OUT = re.compile(
    r"^\s*stop\s*[.!]*\s*$|\bstop\s+(sending|messaging|texting|bhejna|messages?|msg)\b"
    r"|\b(bhejna|messages?|msg)\s+band\s+kar|\b(messages?|msg)\s+mat\s+(bhejo|karo)"
    r"|\bunsubscribe\b|(मैसेज|संदेश)\s*(भेजना\s*)?(बंद|मत)|செய்தி அனுப்பாதீர்",
    re.IGNORECASE,
)

DEMAND = re.compile(
    r"discount|refund|cashback|free delivery|\d\s*%\s*off|छूट|रिफंड|தள்ளுபடி", re.IGNORECASE)
ABUSE = re.compile(
    r"\b(useless|idiots?|stupid|go to hell|worst company|bekaa?r|pagal|dimaag mat)\b"
    r"|बेकार|परेशान मत|பயனற்ற|தொல்லை", re.IGNORECASE)

NUMBER = re.compile(r"(?<!\d)\d{5,7}(?!\d)")  # pincode, possibly mistyped
_CUES = re.compile(r"address|missing|galat|wrong|पता|முகவரி", re.IGNORECASE)
_LANDMARK = [
    re.compile(r"^(?:near|landmark)\s*[:\-]?\s+(.+)$", re.IGNORECASE),
    re.compile(r"^(.+?)\s+(?:ke paas|के पास|அருகில்)$", re.IGNORECASE),
]


def is_address_message(text: str) -> bool:
    return bool(NUMBER.search(text) and re.search(
        r"\bnear\b|landmark|ke paas|के पास|அருகில்", text, re.IGNORECASE))


def parse_address(text: str) -> Dict[str, str]:
    """Return whichever of line1, landmark and pincode the message contains."""
    found: Dict[str, str] = {}
    number = NUMBER.search(text)
    if number:
        found["pincode"] = number.group()

    # Drop opening sentences such as "The address is wrong."
    body = text.strip()
    while True:
        parts = re.split(r"(?<=[.।!])\s+", body, maxsplit=1)
        if len(parts) == 2 and _CUES.search(parts[0]) and not re.search(r"\d|,", parts[0]):
            body = parts[1]
        else:
            break
    body = re.sub(r"^.*?(?:full address|new address|address is|it is)\s*:?\s*", "",
                  body, flags=re.IGNORECASE)

    street = []
    for part in (p.strip(" .।") for p in body.split(",")):
        match = next((m for m in (rule.match(part) for rule in _LANDMARK) if m), None)
        if match:
            found["landmark"] = match.group(1).strip()
        elif part and not NUMBER.search(part) and "landmark" not in found:
            street.append(part)

    # A usable line1 needs a house number and a street or locality
    if len(street) >= 2 and any(ch.isdigit() for ch in ", ".join(street)):
        found["line1"] = ", ".join(street)
    return found


def is_verified(action: str, shipment: dict, expected: dict) -> bool:
    """True only if the shipment read back from the TMS shows the change."""
    if action == "prepaid":
        # The sandbox reports PREPAID_PENDING until the customer pays
        return str(shipment.get("payment_mode", "")).upper() in ("PREPAID", "PREPAID_PENDING")
    if action == "rto":
        return "RTO" in str(shipment.get("status", "")).upper()
    address = shipment.get("address")
    return isinstance(address, dict) and all(
        str(address.get(k, "")).strip() == expected[k]
        for k in ("line1", "landmark", "pincode"))


async def pincode_serviceable(key: str, pincode: str):
    """True or False from the TMS, or None if it could not be checked."""
    client = SandboxTMSClient(api_key=key)
    try:
        result = await client.check_pincode(pincode)
        return client._is_pincode_serviceable(result)
    except Exception:
        logger.warning("Pincode check failed")
        return None
    finally:
        await client.close()


async def write_and_verify(action: str, awb: str, key: str, idem: str, data: dict) -> bool:
    client = SandboxTMSClient(api_key=key)
    try:
        try:
            if action == "prepaid":
                await client.set_payment_mode(awb, "prepaid", idempotency_key=idem)
            elif action == "rto":
                await client.confirm_rto(awb, data["reason"], idempotency_key=idem)
            else:
                await client.update_shipment_address(
                    awb, data["line1"], data["landmark"], data["city"],
                    data["pincode"], idempotency_key=idem)
        except Exception:
            # The write may still have happened, so the read-back decides
            logger.warning("%s write raised an error; reading back", action)
        return is_verified(action, await client.get_shipment(awb), data)
    except Exception:
        logger.warning("%s could not be verified", action)
        return False
    finally:
        await client.close()
