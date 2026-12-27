"""Dellivery RescueAI Backend Application."""

from .config import settings

print(f"Project: {settings.PROJECT_NAME}")
print(f"Version: {settings.VERSION}")
print(f"Environment: {settings.ENVIRONMENT}")
print(f"TMS Base URL: {settings.TMS_BASE_URL}")
