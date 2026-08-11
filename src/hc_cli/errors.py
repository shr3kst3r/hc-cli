from __future__ import annotations


class HcCliError(Exception):
    """Base class for hc-cli errors.

    A plain ``Exception`` on purpose. It used to subclass ``click.ClickException``
    so click's runner would print it and exit; typer >=0.26 vendors its own click
    (``typer._click``) and only catches *its* ClickException, so that inheritance
    silently turned clean errors into tracebacks. Rendering now lives in
    ``hc_cli.cli.run`` — the console-script entry point — and depends on nothing
    from click or typer. Library callers catch ``HcCliError`` like any exception.
    """

    exit_code = 1

    def __init__(self, message: str) -> None:
        super().__init__(message)
        self.message = message


class ConfigError(HcCliError):
    """Raised for missing or invalid configuration."""


class ApiError(HcCliError):
    """Raised when the Healthchecks API returns a non-success response."""

    def __init__(self, status_code: int, message: str, *, body: str | None = None) -> None:
        super().__init__(message)
        self.status_code = status_code
        self.body = body


class AuthError(ApiError):
    """401/403 — the API key is missing, wrong, or lacks permission."""


class NotFoundError(ApiError):
    """404 — the resource does not exist or is not visible to this key."""


class RateLimitError(ApiError):
    """429 — request rate limit exceeded."""


class TransportError(HcCliError):
    """Connection failed before a response was received (DNS/TLS/timeout/etc.)."""


def from_status(status_code: int, body: str | None) -> ApiError:
    message = f"HTTP {status_code}"
    if body:
        message = f"{message}: {body.strip()[:200]}"
    if status_code in (401, 403):
        return AuthError(status_code, message, body=body)
    if status_code == 404:
        return NotFoundError(status_code, message, body=body)
    if status_code == 429:
        return RateLimitError(status_code, message, body=body)
    return ApiError(status_code, message, body=body)
