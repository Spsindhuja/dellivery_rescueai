"""
TMS API Integration for Dellivery RescueAI.

Handles communication with the Dellivery TMS sandbox API.

Features:
- Bearer-token authentication
- Retry logic with exponential backoff and jitter
- HTTP 429 Retry-After handling
- Shared per-API-key rate limiting
- Stable idempotency keys
- Actual TMS sandbox endpoints
- Pagination support
- Structured error handling
"""

import asyncio
import hashlib
import logging
import random
import time

from collections import deque
from datetime import datetime
from email.utils import parsedate_to_datetime
from enum import Enum
from typing import Optional, Dict, Any, List

import httpx

from pydantic import BaseModel, Field
from fastapi import APIRouter, HTTPException

from app.config import settings


# ============================================================
# Logging and Router
# ============================================================

logger = logging.getLogger(__name__)

router = APIRouter(prefix="/tms", tags=["TMS"])


# ============================================================
# TMS Environment
# ============================================================

class TMSEnvironment(str, Enum):
    SANDBOX = "sandbox"
    PRODUCTION = "production"


# ============================================================
# TMS Configuration
# ============================================================

class TMSBaseConfig:
    """Central TMS configuration."""

    SANDBX_BASE_URL = settings.TMS_BASE_URL.rstrip("/")

    RATE_LIMIT_PER_MINUTE = settings.TMS_RATE_LIMIT_PER_MINUTE

    CONNECT_TIMEOUT = 5.0
    READ_TIMEOUT = 10.0
    TOTAL_TIMEOUT = 15.0

    MAX_RETRIES = 5

    BASE_BACKOFF = 0.5
    MAX_BACKOFF = 30.0

    IDEMPOTENCY_KEY_PREFIX = "rescueai_"


# ============================================================
# Shared Rate Limiter
# ============================================================

class SharedRateLimiter:
    """
    Sliding-window rate limiter shared by clients using
    the same API key.

    This prevents multiple client instances from independently
    exceeding the TMS API limit.
    """

    _states: Dict[str, Dict[str, Any]] = {}

    @classmethod
    async def acquire(cls, api_key: str):
        key = api_key or "default"

        if key not in cls._states:
            cls._states[key] = {
                "lock": asyncio.Lock(),
                "timestamps": deque()
            }

        state = cls._states[key]

        async with state["lock"]:

            while True:

                now = time.monotonic()
                timestamps = state["timestamps"]

                # Remove requests older than 60 seconds.
                while timestamps and now - timestamps[0] >= 60:
                    timestamps.popleft()

                if len(timestamps) < TMSBaseConfig.RATE_LIMIT_PER_MINUTE:
                    timestamps.append(now)
                    return

                wait_time = 60 - (now - timestamps[0])

                await asyncio.sleep(max(wait_time, 0.01))


# ============================================================
# Pydantic Models
# ============================================================

class TMSIdempotencyKey(BaseModel):
    key: str

    created_at: datetime = Field(default_factory=datetime.now)

    used: bool = False


class TMSError(BaseModel):
    error_code: str

    message: str

    timestamp: datetime = Field(default_factory=datetime.now)

    retry_after: Optional[float] = None

    idempotency_key: Optional[str] = None


class NDREvent(BaseModel):
    awb: str

    customer_name: str

    customer_phone: str

    ndr_reason_code: int

    ndr_reason: str

    order_value: float

    delivery_address: str

    pincode: str

    timestamp: datetime = Field(default_factory=datetime.now)

    shipment_id: str


class CustomerOutcome(BaseModel):

    preferred_delivery_date: Optional[str] = None

    preferred_delivery_slot: Optional[str] = None

    corrected_address: Optional[str] = None

    pincode: Optional[str] = None

    landmark: Optional[str] = None

    prepaid_preference: Optional[bool] = None

    final_outcome: str

    ndr_reason: str

    language: str


# ============================================================
# TMS Status
# ============================================================

@router.get("/status")
async def tms_status():
    """Return TMS integration status."""

    status = "not_configured"
    if settings.TMS_API_KEY:
        client = SandboxTMSClient()
        try:
            await client.list_ndr_events(limit=1)
            status = "connected"
        except Exception:
            status = "unreachable"
        finally:
            await client.close()
    return {
        "status": status,
        "sandbox_url": TMSBaseConfig.SANDBX_BASE_URL
    }


# ============================================================
# Base TMS Client
# ============================================================

class TMSBaseClient:
    """Base client for all TMS API operations."""

    def __init__(
        self,
        base_url: str = TMSBaseConfig.SANDBX_BASE_URL,
        api_key: str = "",
        environment: TMSEnvironment = TMSEnvironment.SANDBOX
    ):

        self.base_url = base_url.rstrip("/")

        self.api_key = api_key

        self.environment = environment

        self.client = httpx.AsyncClient(
            timeout=httpx.Timeout(
                TMSBaseConfig.TOTAL_TIMEOUT,
                connect=TMSBaseConfig.CONNECT_TIMEOUT,
                read=TMSBaseConfig.READ_TIMEOUT
            ),
            limits=httpx.Limits(
                max_connections=20,
                max_keepalive_connections=5
            )
        )

    async def __aenter__(self):
        return self

    async def __aexit__(self, *exc_info):
        await self.close()

    async def close(self):
        """Close HTTP client."""

        if not self.client.is_closed:
            await self.client.aclose()

    async def _rate_limit(self):
        """Apply shared per-key rate limiting."""

        await SharedRateLimiter.acquire(self.api_key)

    # --------------------------------------------------------
    # Authentication
    # --------------------------------------------------------

    def _headers(
        self,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, str]:

        headers = {
            "Authorization": f"Bearer {self.api_key}",
            "Content-Type": "application/json",
            "Accept": "application/json"
        }

        if idempotency_key:
            headers["Idempotency-Key"] = idempotency_key

        return headers

    # --------------------------------------------------------
    # Idempotency
    # --------------------------------------------------------

    def _generate_idempotency_key(
        self,
        operation: str,
        awb: str
    ) -> str:
        """
        Generate a deterministic key.

        The same operation and AWB produce the same key,
        allowing retries to be deduplicated by the TMS.

        For a later legitimate operation on the same AWB,
        callers should provide a new explicit idempotency key.
        """

        raw = (
            f"{self.environment.value}:"
            f"{operation}:"
            f"{awb}"
        )

        digest = hashlib.sha256(
            raw.encode("utf-8")
        ).hexdigest()[:24]

        return f"{TMSBaseConfig.IDEMPOTENCY_KEY_PREFIX}{digest}"

    # --------------------------------------------------------
    # Retry-After Parsing
    # --------------------------------------------------------

    @staticmethod
    def _get_retry_after(response: httpx.Response) -> Optional[float]:
        """Read Retry-After as seconds or HTTP date."""

        value = response.headers.get("Retry-After")

        if not value:
            return None

        try:
            return max(float(value), 0.0)

        except ValueError:
            try:
                retry_date = parsedate_to_datetime(value)

                return max(
                    (retry_date - datetime.now(retry_date.tzinfo)).total_seconds(),
                    0.0
                )

            except (TypeError, ValueError, OverflowError):
                return None

    # --------------------------------------------------------
    # HTTP Request With Retry
    # --------------------------------------------------------

    async def _request_with_retry(
        self,
        method: str,
        url: str,
        **kwargs
    ) -> httpx.Response:

        last_exception = None

        retryable_status_codes = {
            429,
            500,
            502,
            503,
            504
        }

        for attempt in range(TMSBaseConfig.MAX_RETRIES + 1):

            try:

                await self._rate_limit()

                response = await self.client.request(
                    method=method,
                    url=url,
                    **kwargs
                )

                # Successful response or non-retryable error.
                if response.status_code not in retryable_status_codes:
                    return response

                # Return final response after retries are exhausted.
                if attempt >= TMSBaseConfig.MAX_RETRIES:
                    return response

                # Respect server-provided Retry-After.
                retry_after = self._get_retry_after(response)

                if response.status_code == 429 and retry_after is not None:
                    wait_time = retry_after

                elif retry_after is not None:
                    wait_time = retry_after

                else:
                    backoff = min(
                        TMSBaseConfig.BASE_BACKOFF * (2 ** attempt),
                        TMSBaseConfig.MAX_BACKOFF
                    )

                    jitter = random.uniform(0, backoff * 0.2)

                    wait_time = backoff + jitter

                logger.warning(
                    "TMS returned HTTP %s. "
                    "Retrying in %.2f seconds. Attempt %s/%s",
                    response.status_code,
                    wait_time,
                    attempt + 1,
                    TMSBaseConfig.MAX_RETRIES
                )

                await asyncio.sleep(wait_time)

            except (
                httpx.TimeoutException,
                httpx.ConnectError,
                httpx.NetworkError
            ) as exc:

                last_exception = exc

                if attempt >= TMSBaseConfig.MAX_RETRIES:
                    break

                backoff = min(
                    TMSBaseConfig.BASE_BACKOFF * (2 ** attempt),
                    TMSBaseConfig.MAX_BACKOFF
                )

                wait_time = backoff + random.uniform(
                    0,
                    backoff * 0.2
                )

                logger.warning(
                    "TMS network error. "
                    "Retrying in %.2f seconds. Attempt %s/%s",
                    wait_time,
                    attempt + 1,
                    TMSBaseConfig.MAX_RETRIES
                )

                await asyncio.sleep(wait_time)

        if last_exception:
            raise HTTPException(
                status_code=503,
                detail="TMS API unavailable after network retries."
            ) from last_exception

        raise HTTPException(
            status_code=503,
            detail="TMS API unavailable after all retries."
        )

    # --------------------------------------------------------
    # Response Helpers
    # --------------------------------------------------------

    @staticmethod
    def _response_json(response: httpx.Response) -> Any:

        try:
            return response.json()

        except ValueError:

            raise HTTPException(
                status_code=502,
                detail="TMS returned an invalid JSON response."
            )

    @staticmethod
    def _handle_error(response: httpx.Response, operation: str):

        logger.error(
            "TMS operation '%s' failed with HTTP %s.",
            operation,
            response.status_code
        )

        raise HTTPException(
            status_code=response.status_code,
            detail={
                "message": f"TMS operation failed: {operation}",
                "tms_response": response.text[:1000]
            }
        )

    async def _handle_pagination(
        self,
        response: httpx.Response
    ) -> Dict[str, Any]:
        """
        Parse actual page-based TMS pagination.

        The TMS returns next_page as pagination metadata.
        """

        data = self._response_json(response)

        if isinstance(data, dict):

            return {
                "data": data,
                "pagination": {
                    "next_page": data.get("next_page"),
                    "current_page": data.get("page", 1)
                }
            }

        return {
            "data": data,
            "pagination": {
                "next_page": None,
                "current_page": 1
            }
        }

    async def _extract_idempotency_key(
        self,
        response: httpx.Response
    ) -> Optional[str]:

        key = response.headers.get("Idempotency-Key")

        if key:
            return key

        try:
            body = response.json()

            if isinstance(body, dict):
                return body.get("idempotency_key")

        except ValueError:
            pass

        return None

    # --------------------------------------------------------
    # Generic Write Helper
    # --------------------------------------------------------

    async def _write(
        self,
        method: str,
        path: str,
        payload: Dict[str, Any],
        operation: str,
        awb: str,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        key = idempotency_key or self._generate_idempotency_key(
            operation,
            awb
        )

        response = await self._request_with_retry(
            method,
            f"{self.base_url}{path}",
            headers=self._headers(key),
            json=payload
        )

        if 200 <= response.status_code < 300:

            result = (
                self._response_json(response)
                if response.content
                else {}
            )

            return {
                "status": "success",
                "data": result,
                "idempotency_key_used": key,
                "write_back_succeeded": True
            }

        return {
            "status": "error",
            "message": response.text[:1000],
            "idempotency_key_used": key,
            "write_back_succeeded": False
        }


# ============================================================
# NDR Operations
# ============================================================

class NDROperationsClient(TMSBaseClient):
    """Client for NDR-related TMS operations."""

    def __init__(self, api_key: str = ""):

        super().__init__(
            environment=TMSEnvironment.SANDBOX
        )

        self.api_key = (
            api_key or self._get_default_sandbox_key()
        )

    def _get_default_sandbox_key(self) -> str:

        return settings.TMS_API_KEY or ""

    # --------------------------------------------------------
    # Get NDR Event By AWB
    # --------------------------------------------------------

    async def get_ndr_event(
        self,
        awb: str
    ) -> Optional[Dict[str, Any]]:

        response = await self._request_with_retry(
            "GET",
            f"{self.base_url}/v1/ndr",
            params={"awb": awb},
            headers=self._headers()
        )

        if response.status_code == 404:
            return None

        if response.status_code != 200:
            self._handle_error(response, "get_ndr_event")

        result = self._response_json(response)

        # Some APIs return a list for AWB queries.
        if isinstance(result, list):

            if not result:
                return None

            return result[0]

        # Handle a possible data envelope.
        if isinstance(result, dict):

            if "data" in result:
                data = result["data"]

                if isinstance(data, list):
                    return data[0] if data else None

                if isinstance(data, dict):
                    return data

        return result

    # --------------------------------------------------------
    # List NDR Events
    # --------------------------------------------------------

    async def list_ndr_events(
        self,
        skip: int = 0,
        limit: int = 50,
        ndr_reason: Optional[int] = None,
        status: str = "open"
    ) -> Dict[str, Any]:

        if status not in ("open", "closed"):
            raise HTTPException(
                status_code=400,
                detail="Status must be open or closed."
            )

        if limit < 1:
            raise HTTPException(
                status_code=400,
                detail="Limit must be greater than zero."
            )

        # Convert skip/limit to the actual TMS page parameters.
        page = (skip // limit) + 1

        params = {
            "status": status,
            "page": page,
            "per_page": min(limit, 50)
        }

        response = await self._request_with_retry(
            "GET",
            f"{self.base_url}/v1/ndr",
            params=params,
            headers=self._headers()
        )

        if response.status_code != 200:
            self._handle_error(response, "list_ndr_events")

        return await self._handle_pagination(response)

    # --------------------------------------------------------
    # Record NDR Event
    # --------------------------------------------------------

    async def record_ndr_event(
        self,
        ndr_event: NDREvent,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        # The sandbox documentation does not provide an
        # endpoint for creating NDR events through this route.
        # Use POST /v1/sandbox/ndr for sandbox test creation.

        logger.warning(
            "record_ndr_event is not supported by the documented "
            "TMS NDR API. Use create_test_ndr instead."
        )

        return {
            "status": "error",
            "message": "No documented TMS endpoint exists for recording NDR events.",
            "write_back_succeeded": False
        }

    # --------------------------------------------------------
    # Compatibility Method
    # --------------------------------------------------------

    async def update_ndr_status(
        self,
        awb: str,
        status_updates: Dict[str, Any],
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        """
        Compatibility method.

        The documented TMS API does not provide PATCH
        /v1/ndr/{awb}/status.

        Address updates must use update_shipment_address()
        with all required address fields.
        """

        if "corrected_address" in status_updates:

            required = (
                "line1",
                "landmark",
                "city",
                "pincode"
            )

            if not all(status_updates.get(field) for field in required):

                return {
                    "status": "error",
                    "message": (
                        "Address update requires line1, landmark, "
                        "city and pincode. These fields must be "
                        "collected and validated before write-back."
                    ),
                    "write_back_succeeded": False
                }

            return await self.update_shipment_address(
                awb=awb,
                line1=status_updates["line1"],
                landmark=status_updates["landmark"],
                city=status_updates["city"],
                pincode=status_updates["pincode"],
                idempotency_key=idempotency_key
            )

        return {
            "status": "error",
            "message": "The requested NDR status update is not supported by the documented TMS API.",
            "write_back_succeeded": False
        }

    # --------------------------------------------------------
    # Shipment Details
    # --------------------------------------------------------

    async def get_shipment(
        self,
        awb: str
    ) -> Dict[str, Any]:

        response = await self._request_with_retry(
            "GET",
            f"{self.base_url}/v1/shipments/{awb}",
            headers=self._headers()
        )

        if response.status_code != 200:
            self._handle_error(response, "get_shipment")

        return self._response_json(response)

    # --------------------------------------------------------
    # Schedule Reattempt
    # --------------------------------------------------------

    async def schedule_reattempt(
        self,
        awb: str,
        date: str,
        slot: str,
        note: str = "",
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        allowed_slots = {
            "morning",
            "afternoon",
            "evening"
        }

        if slot not in allowed_slots:

            return {
                "status": "error",
                "message": "Invalid delivery slot.",
                "write_back_succeeded": False
            }

        return await self._write(
            method="POST",
            path=f"/v1/shipments/{awb}/reattempt",
            payload={
                "date": date,
                "slot": slot,
                "note": note
            },
            operation="reattempt",
            awb=awb,
            idempotency_key=idempotency_key
        )

    # --------------------------------------------------------
    # Update Shipment Address
    # --------------------------------------------------------

    async def update_shipment_address(
        self,
        awb: str,
        line1: str,
        landmark: str,
        city: str,
        pincode: str,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        required_values = [
            line1,
            landmark,
            city,
            pincode
        ]

        if not all(str(value).strip() for value in required_values):

            return {
                "status": "error",
                "message": "All address fields are required.",
                "write_back_succeeded": False
            }

        # Check pincode serviceability first.
        pincode_result = await self.check_pincode(pincode)

        if not self._is_pincode_serviceable(pincode_result):

            return {
                "status": "error",
                "message": "The provided pincode is not serviceable.",
                "pincode_result": pincode_result,
                "write_back_succeeded": False
            }

        return await self._write(
            method="POST",
            path=f"/v1/shipments/{awb}/address",
            payload={
                "line1": line1,
                "landmark": landmark,
                "city": city,
                "pincode": pincode
            },
            operation="address_update",
            awb=awb,
            idempotency_key=idempotency_key
        )

    # --------------------------------------------------------
    # Pincode Serviceability
    # --------------------------------------------------------

    async def check_pincode(
        self,
        pincode: str
    ) -> Dict[str, Any]:

        response = await self._request_with_retry(
            "GET",
            f"{self.base_url}/v1/pincodes/{pincode}",
            headers=self._headers()
        )

        if response.status_code != 200:
            self._handle_error(response, "check_pincode")

        return self._response_json(response)

    @staticmethod
    def _is_pincode_serviceable(
        result: Dict[str, Any]
    ) -> bool:

        """
        Interpret the serviceability response.

        Fail closed if the response does not explicitly
        confirm serviceability.
        """

        if not isinstance(result, dict):
            return False

        if "serviceable" in result:
            return result["serviceable"] is True

        data = result.get("data")

        if isinstance(data, dict):
            return data.get("serviceable") is True

        return False

    # --------------------------------------------------------
    # Create Test NDR
    # --------------------------------------------------------

    async def create_test_ndr(
        self,
        reason_code: str,
        language: str,
        customer_name: str
    ) -> Dict[str, Any]:

        response = await self._request_with_retry(
            "POST",
            f"{self.base_url}/v1/sandbox/ndr",
            headers=self._headers(),
            json={
                "reason_code": reason_code,
                "language": language,
                "customer_name": customer_name
            }
        )

        if response.status_code not in (200, 201):
            self._handle_error(response, "create_test_ndr")

        return self._response_json(response)


# ============================================================
# Customer Operations
# ============================================================

class CustomerOperationsClient(TMSBaseClient):
    """Client for customer-related TMS operations."""

    # --------------------------------------------------------
    # Set Payment Mode To Prepaid
    # --------------------------------------------------------

    async def set_payment_mode(
        self,
        awb: str,
        mode: str = "prepaid",
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        if mode != "prepaid":

            return {
                "status": "error",
                "message": "Only prepaid conversion is supported.",
                "write_back_succeeded": False
            }

        return await self._write(
            method="POST",
            path=f"/v1/shipments/{awb}/payment-mode",
            payload={
                "mode": mode
            },
            operation="payment_mode",
            awb=awb,
            idempotency_key=idempotency_key
        )

    # --------------------------------------------------------
    # Compatibility Method
    # --------------------------------------------------------

    async def update_customer_preference(
        self,
        awb: str,
        preference_updates: Dict[str, Any],
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        """
        Route supported preferences to documented TMS operations.
        """

        if preference_updates.get("mode") == "prepaid":

            return await self.set_payment_mode(
                awb,
                "prepaid",
                idempotency_key
            )

        return {
            "status": "error",
            "message": "Unsupported customer preference update.",
            "write_back_succeeded": False
        }

    # --------------------------------------------------------
    # Confirm RTO
    # --------------------------------------------------------

    async def confirm_rto(
        self,
        awb: str,
        reason: str = "customer_unreachable",
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        return await self._write(
            method="POST",
            path=f"/v1/shipments/{awb}/rto",
            payload={
                "reason": reason
            },
            operation="confirm_rto",
            awb=awb,
            idempotency_key=idempotency_key
        )

    # --------------------------------------------------------
    # Customer Opt-Out
    # --------------------------------------------------------

    async def opt_out_customer(
        self,
        awb: str,
        idempotency_key: Optional[str] = None
    ) -> Dict[str, Any]:

        return await self._write(
            method="POST",
            path=f"/v1/shipments/{awb}/opt-out",
            payload={},
            operation="customer_opt_out",
            awb=awb,
            idempotency_key=idempotency_key
        )


# ============================================================
# Sandbox TMS Client
# ============================================================

class SandboxTMSClient(
    NDROperationsClient,
    CustomerOperationsClient
):
    """
    Combined sandbox client.

    Provides NDR and customer operations through
    a single HTTP client.
    """

    def __init__(self, api_key: str = ""):

        super().__init__(api_key=api_key)

        self.environment = TMSEnvironment.SANDBOX

    # --------------------------------------------------------
    # Create Sandbox Tenant
    # --------------------------------------------------------

    async def create_tenant(
        self,
        name: str = "Dellivery RescueAI"
    ) -> Dict[str, Any]:

        """
        Create a sandbox tenant.

        POST /v1/sandbox/tenants

        The documented request body requires a name.
        """

        response = await self._request_with_retry(
            "POST",
            f"{self.base_url}/v1/sandbox/tenants",
            headers={
                "Content-Type": "application/json",
                "Accept": "application/json"
            },
            json={
                "name": name
            }
        )

        if response.status_code not in (200, 201):
            self._handle_error(response, "create_tenant")

        return self._response_json(response)

    # --------------------------------------------------------
    # List Sandbox Tenants
    # --------------------------------------------------------

    async def list_tenants(self) -> Dict[str, Any]:

        response = await self._request_with_retry(
            "GET",
            f"{self.base_url}/v1/sandbox/tenants",
            headers=self._headers()
        )

        if response.status_code != 200:
            self._handle_error(response, "list_tenants")

        return await self._handle_pagination(response)