import logging
from fastapi import HTTPException

log = logging.getLogger("investai")
for name in ("openai", "httpx", "httpcore"):
    logging.getLogger(name).setLevel(logging.WARNING)


def fail(status, code, message):
    log.warning("status=%d code=%s", status, code)
    raise HTTPException(status, {"code": code, "message": message})


def upstream(service, status, code=None):
    if status == 401:
        fail(502, "provider_auth", f"{service} rejected server credentials.")
    if status == 403:
        fail(
            403,
            "access_denied",
            f"{service} denied access. Check permissions and plan coverage.",
        )
    if code == "insufficient_quota":
        fail(429, "quota", "OpenAI quota exhausted. Check billing.")
    if status == 429:
        fail(429, "provider_limit", f"{service} rate limit reached. Try later.")
    if status in (408, 504):
        fail(504, "timeout", f"{service} timed out.")
    if code == "model_not_found":
        fail(502, "model", "Configured AI model unavailable or inaccessible.")
    fail(503 if status == 503 else 502, "provider_error", f"{service} request failed.")


def malformed():
    fail(502, "invalid_data", "Provider returned unusable data.")
