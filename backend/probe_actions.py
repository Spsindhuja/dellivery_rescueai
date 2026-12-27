"""Try prepaid, RTO and address update on 3 SANDBOX shipments and read each back.

This really changes those shipments. No customer details or keys are printed.
"""
import asyncio
import time

import httpx

from app.api.tms import SandboxTMSClient
from app.config import settings
from app.services.actions import write_and_verify


async def main():
    response = httpx.get(f"{settings.TMS_BASE_URL}/v1/ndr?status=open&page=1&per_page=10",
                         headers={"Authorization": f"Bearer {settings.TMS_API_KEY}"},
                         timeout=60)
    if response.status_code != 200:
        raise SystemExit(f"Could not list NDRs (HTTP {response.status_code}). Run again.")
    rows = response.json()
    rows = rows.get("data", rows) if isinstance(rows, dict) else rows
    rows = [r for r in rows if r["awb"] != "DLV47B8100000"][:3]
    key, run = settings.TMS_API_KEY, int(time.time())

    for action, row in zip(("prepaid", "rto", "address"), rows):
        awb, pin = row["awb"], str(row["address"]["pincode"])
        data = {"reason": "sandbox probe", "line1": "Flat 1, Probe Street",
                "landmark": "Probe Park", "city": row["address"]["city"], "pincode": pin}
        ok = await write_and_verify(action, awb, key, f"probe-{action}-{run}", data)

        client = SandboxTMSClient(api_key=key)
        try:
            shipment = await client.get_shipment(awb)
            if action == "address":
                print("pincode response:", await client.check_pincode(pin))
                address = shipment.get("address")
                print("address fields:", list(address) if isinstance(address, dict)
                      else type(address).__name__)
        finally:
            await client.close()
        print(f"{action}: verified={ok} | status={shipment.get('status')} | "
              f"payment_mode={shipment.get('payment_mode')} | awb={awb}")


asyncio.run(main())
