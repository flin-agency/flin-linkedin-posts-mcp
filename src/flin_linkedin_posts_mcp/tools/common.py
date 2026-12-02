from __future__ import annotations

from typing import Any, Callable, Mapping

from ..auth import load_valid_token
from ..config import LinkedInPostsSettings
from ..errors import LinkedInPermissionError
from ..linkedin_client import LinkedInClient, RequestBudget
from ..response import ok_response


def build_ok_response(
    *,
    data: Any,
    api_version: str,
    request_id: str | None,
    next_after: str | None = None,
    has_next: bool = False,
) -> dict[str, Any]:
    return ok_response(
        data=data,
        next_after=next_after,
        has_next=has_next,
        api_version=api_version,
        request_id=request_id,
    )


def build_entity_response(
    *,
    payload: Mapping[str, Any],
    api_version: str,
    request_id: str | None,
) -> dict[str, Any]:
    return build_ok_response(
        data=dict(payload),
        api_version=api_version,
        request_id=request_id,
    )


def as_int(value: Any, *, parameter_name: str, default: int, minimum: int, maximum: int) -> int:
    if value is None:
        return default
    if isinstance(value, bool) or not isinstance(value, int):
        raise ValueError(f"{parameter_name} must be an integer")
    if not minimum <= value <= maximum:
        raise ValueError(f"{parameter_name} must be between {minimum} and {maximum}")
    return value


def with_linkedin_client(
    *,
    client: Any | None,
    settings: LinkedInPostsSettings,
    callback: Callable[[Any], Any],
    connection: str = "portability",
    required_scope: str | None = None,
    budget: RequestBudget | None = None,
) -> Any:
    if client is not None:
        return callback(client)
    # Explicit social permissions on the primary app remain usable for legacy
    # installations; analytics never falls back when a second app is configured.
    if connection == "analytics" and required_scope is None and settings.analytics is None:
        selected = settings
    else:
        selected = settings.for_connection(connection)
    settings = selected
    token = load_valid_token(settings)
    if required_scope and token.scope is not None and required_scope not in token.scope.replace(",", " ").split():
        raise LinkedInPermissionError(
            f"The {connection} token lacks {required_scope}. Add it to "
            "LINKEDIN_ANALYTICS_SCOPES (or LINKEDIN_SCOPES for a shared app), "
            "check the app's approved permissions and rerun login "
            f"with connection='{connection}'."
        )
    runtime_client = LinkedInClient(
        access_token=token.access_token,
        api_version=settings.api_version,
        restli_protocol_version=settings.restli_protocol_version,
        timeout_seconds=settings.timeout_seconds,
        max_retries=settings.max_retries,
        request_budget=budget,
    )
    try:
        return callback(runtime_client)
    finally:
        runtime_client.close()
