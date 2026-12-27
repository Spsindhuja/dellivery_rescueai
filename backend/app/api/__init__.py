"""TMS API Integration for Dellivery RescueAI.

Handles all communication with the Dellivery TMS sandbox API.
Features: authentication, retry logic, exponential backoff with jitter,
pagination, rate limiting, idempotent write-back, and structured error handling.
"""
