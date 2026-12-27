"""Schedule ONE sandbox reattempt and show how the shipment changes.

Customer details are hidden in the output. Your API key is never printed.
"""
import asyncio
import json
import sys
from datetime import datetime, timedelta

from app.api.tms import SandboxTMSClient
from app.schemas.conversation import IST

HIDE = {"customer", "address", "name", "phone", "line1", "landmark"}


def redact(value):
    if isinstance(value, dict):
        return {k: "<hidden>" if k in HIDE else redact(v) for k, v in value.items()}
    if isinstance(value, list):
        return [redact(v) for v in value]
    return value


def show(title, value):
    print(f"\n===== {title} =====")
    print(json.dumps(redact(value), indent=2, ensure_ascii=False))


async def main(awb):
    day = datetime.now(IST).date() + timedelta(days=1)
    if day.weekday() == 6:  # no Sunday deliveries
        day += timedelta(days=1)

    client = SandboxTMSClient()  # reads the key from .env
    try:
        show("BEFORE", await client.get_shipment(awb))
        show("WRITE RESULT", await client.schedule_reattempt(
            awb, day.isoformat(), "evening", "write-back probe",
            idempotency_key=f"probe-{awb}-{day}-evening",
        ))
        show("AFTER", await client.get_shipment(awb))
    finally:
        await client.close()


if __name__ == "__main__":
    if len(sys.argv) != 2:
        raise SystemExit("Usage: python probe_reattempt.py YOUR_AWB")
    asyncio.run(main(sys.argv[1]))
