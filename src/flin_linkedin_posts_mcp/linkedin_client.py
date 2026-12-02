from __future__ import annotations

from dataclasses import dataclass
import time
from typing import Any, Mapping
import re
from urllib.parse import parse_qsl, quote, unquote, urlencode, urlsplit

import httpx

from .security import redact
from .config import DEFAULT_API_VERSION, MEMBER_SNAPSHOT_API_VERSION
from .errors import (
    LinkedInAPIError,
    LinkedInPostsError,
    LinkedInAuthError,
    LinkedInPermissionError,
    LinkedInRateLimitError,
    LinkedInValidationError,
)


@dataclass(slots=True)
class _RequestResult:
    payload: dict[str, Any]
    request_id: str | None


@dataclass
class RequestBudget:
    limit: int
    used: int = 0
    rate_limited: bool = False

    def consume(self) -> None:
        if self.rate_limited:
            raise LinkedInRateLimitError("LinkedIn rate limit reached earlier in this invocation; remaining metrics were not requested")
        if self.used >= self.limit:
            raise LinkedInRateLimitError("Per-call engagement request budget exhausted; remaining metrics were not requested")
        self.used += 1


class LinkedInClient:
    def __init__(
        self,
        *,
        access_token: str,
        api_version: str,
        restli_protocol_version: str,
        timeout_seconds: float,
        max_retries: int,
        client: httpx.Client | None = None,
        request_budget: RequestBudget | None = None,
    ) -> None:
        self.access_token = access_token
        self.api_version = api_version
        self.restli_protocol_version = restli_protocol_version
        self.timeout_seconds = timeout_seconds
        self.max_retries = max_retries
        self._client = client or httpx.Client(timeout=self.timeout_seconds)
        self._owns_client = client is None
        self.last_request_id: str | None = None
        self.request_budget = request_budget

    def __enter__(self) -> "LinkedInClient":
        return self

    def __exit__(self, exc_type, exc, tb) -> None:
        self.close()

    def close(self) -> None:
        if self._owns_client:
            self._client.close()

    def get_json(
        self,
        path: str,
        params: Mapping[str, Any] | None = None,
        *,
        api_version_override: str | None = None,
    ) -> dict[str, Any]:
        result = self.request_json("GET", path, params=params, api_version_override=api_version_override)
        self.last_request_id = result.request_id
        return result.payload

    def get_json_url(
        self,
        url: str,
        params: Mapping[str, Any] | None = None,
        *,
        api_version_override: str | None = None,
    ) -> dict[str, Any]:
        result = self.request_json("GET", url, params=params, api_version_override=api_version_override)
        self.last_request_id = result.request_id
        return result.payload

    def get_member_snapshot_data(
        self,
        *,
        domain: str | None = None,
        count: int = 100,
        start: int | None = None,
    ) -> dict[str, Any]:
        params: dict[str, Any] = {"q": "criteria", "count": count}
        if domain:
            params["domain"] = domain
        if start is not None:
            params["start"] = start
        return self.get_json(
            "memberSnapshotData",
            params=params,
            api_version_override=MEMBER_SNAPSHOT_API_VERSION,
        )

    def get_social_metadata(self, entity_urn: str) -> dict[str, Any]:
        normalized = normalize_post_urn(entity_urn)
        encoded = quote(normalized, safe="")
        return self.get_json(
            f"socialMetadata/{encoded}",
            api_version_override=_engagement_api_version(self.api_version),
        )

    def batch_get_social_metadata(self, entity_urns: list[str]) -> dict[str, Any]:
        normalized = list(dict.fromkeys(normalize_post_urn(entity_urn) for entity_urn in entity_urns))
        if not normalized:
            return {"results": {}, "errors": {}, "statuses": {}}
        ids = f"List({','.join(normalized)})"
        return self.get_json(
            "socialMetadata",
            params={"ids": ids},
            api_version_override=_engagement_api_version(self.api_version),
        )

    def get_member_post_analytics(
        self,
        entity_urn: str | None = None,
        *,
        query_type: str,
        aggregation: str = "TOTAL",
        date_range: str | None = None,
    ) -> dict[str, Any]:
        # Rest.li requires an encoded URN inside an unescaped union. Passing
        # that pre-encoded value through params would encode '%' a second time.
        finder = (
            f"q=entity&entity={format_member_post_analytics_entity(entity_urn)}"
            if entity_urn is not None else "q=me"
        )
        params = {"queryType": query_type, "aggregation": aggregation}
        if date_range is not None:
            params["dateRange"] = date_range
        query = urlencode(params, safe="():,")
        return self.get_json(
            f"memberCreatorPostAnalytics?{finder}&{query}",
            api_version_override=_engagement_api_version(self.api_version),
        )

    def get_member_follower_statistics(self, *, date_range: str | None = None) -> dict[str, Any]:
        params = {"q": "dateRange", "dateRange": date_range} if date_range else {"q": "me"}
        return self.get_json(
            "memberFollowersCount?" + urlencode(params, safe="():,"),
            api_version_override=_engagement_api_version(self.api_version),
        )

    def find_organization(self, vanity_name: str) -> dict[str, Any]:
        return self.get_json(
            "organizations", {"q": "vanityName", "vanityName": vanity_name},
            api_version_override=_engagement_api_version(self.api_version),
        )

    def get_organization_posts(self, organization: str, start: int, count: int) -> dict[str, Any]:
        return self.get_json(
            "posts", {"q": "author", "author": organization, "sortBy": "CREATED",
                      "viewContext": "READER", "start": start, "count": count},
            api_version_override=_engagement_api_version(self.api_version),
        )

    def get_organization_share_statistics(self, organization: str, post: str | None) -> dict[str, Any]:
        query = urlencode({"q": "organizationalEntity", "organizationalEntity": organization})
        if post is not None:
            field = "shares" if post.startswith("urn:li:share:") else "ugcPosts"
            query += f"&{field}=List({quote(post, safe='')})"
        return self.get_json(
            f"organizationalEntityShareStatistics?{query}",
            api_version_override=_engagement_api_version(self.api_version),
        )

    def iter_member_snapshot_elements(
        self,
        *,
        domain: str | None = None,
        page_size: int = 100,
    ):
        start: int | None = None
        for _ in range(1000):
            payload = self.get_member_snapshot_data(domain=domain, count=page_size, start=start)
            elements = payload.get("elements", []) if isinstance(payload, Mapping) else []
            for element in elements:
                if isinstance(element, Mapping):
                    yield element
            next_start = next_start_from_paging(payload.get("paging") if isinstance(payload, Mapping) else None)
            if next_start is None:
                return
            if next_start <= (start or 0):
                raise LinkedInAPIError("LinkedIn snapshot pagination did not advance")
            start = next_start
        raise LinkedInAPIError("LinkedIn snapshot pagination exceeded the 1000-page safety limit")

    def request_json(
        self,
        method: str,
        path: str,
        *,
        params: Mapping[str, Any] | None = None,
        json_body: Mapping[str, Any] | None = None,
        api_version_override: str | None = None,
    ) -> _RequestResult:
        if method.upper() != "GET":
            raise LinkedInValidationError("Only read-only GET requests are allowed")
        url = self._build_url(path)
        request_params = dict(params) if params else None
        request_headers = {
            "Authorization": f"Bearer {self.access_token}",
            "Linkedin-Version": api_version_override or self.api_version,
            "X-Restli-Protocol-Version": self.restli_protocol_version,
        }
        restli_method_override = self._restli_method_override(method=method, path=path, params=params)
        if restli_method_override is not None:
            request_headers["X-RestLi-Method"] = restli_method_override

        attempts = 0
        while True:
            if self.request_budget is not None:
                self.request_budget.consume()
            response = self._client.request(
                method,
                url,
                params=request_params,
                headers=request_headers,
                json=dict(json_body or {}) if json_body is not None else None,
                follow_redirects=False,
            )
            request_id = self._request_id_from_response(response)

            if 300 <= response.status_code < 400:
                raise LinkedInAPIError("LinkedIn API redirects are not allowed")
            if response.status_code < 400:
                payload = response.json() if response.content else {}
                return _RequestResult(payload=payload if isinstance(payload, dict) else {}, request_id=request_id)

            error = self._error_from_response(response, request_id=request_id)
            if response.status_code == 429 and self.request_budget is not None:
                self.request_budget.rate_limited = True
            if self._should_retry(response.status_code) and attempts < self.max_retries and not (
                response.status_code == 429 and self.request_budget is not None
            ):
                time.sleep(self._backoff_seconds(attempts))
                attempts += 1
                continue
            raise error

    @staticmethod
    def _build_url(path: str) -> str:
        parsed = urlsplit(path)
        if parsed.scheme or parsed.netloc:
            if (
                parsed.scheme != "https"
                or parsed.netloc != "api.linkedin.com"
                or not parsed.path.startswith(("/rest/", "/v2/"))
                or parsed.fragment
            ):
                raise LinkedInValidationError("Only HTTPS LinkedIn API URLs are allowed")
            return path
        clean_path = path.lstrip("/")
        return f"https://api.linkedin.com/rest/{clean_path}"

    @staticmethod
    def _request_id_from_response(response: httpx.Response) -> str | None:
        return (
            response.headers.get("x-li-request-id")
            or response.headers.get("x-restli-id")
            or response.headers.get("x-linkedin-id")
        )

    @staticmethod
    def _should_retry(status_code: int) -> bool:
        return status_code == 429 or 500 <= status_code < 600

    @staticmethod
    def _backoff_seconds(attempt: int) -> float:
        return min(2.0**attempt * 0.5, 8.0)

    def _error_from_response(self, response: httpx.Response, *, request_id: str | None) -> LinkedInPostsError:
        payload = redact(_safe_json(response), self.access_token)
        message = (
            str(payload.get("message"))
            if isinstance(payload.get("message"), str)
            else redact(response.text, self.access_token) or "LinkedIn API request failed"
        )

        details = {
            "status_code": response.status_code,
            "api_version": response.request.headers.get("Linkedin-Version"),
            "error": payload,
        }

        if response.status_code == 401:
            return LinkedInAuthError(message, status_code=response.status_code, request_id=request_id, details=details)
        if response.status_code == 403:
            return LinkedInPermissionError(message, status_code=response.status_code, request_id=request_id, details=details)
        if response.status_code == 429:
            return LinkedInRateLimitError(message, status_code=response.status_code, request_id=request_id, details=details)
        if response.status_code in {400, 404, 422}:
            return LinkedInValidationError(message, status_code=response.status_code, request_id=request_id, details=details)
        return LinkedInAPIError(message, status_code=response.status_code, request_id=request_id, details=details)

    @staticmethod
    def _restli_method_override(*, method: str, path: str, params: Mapping[str, Any] | None) -> str | None:
        if method.strip().upper() != "GET":
            return None
        split_path = urlsplit(path)
        if split_path.netloc == "api.linkedin.com" and split_path.path.startswith("/v2/"):
            return None

        query_keys: set[str] = set()
        for key, _ in parse_qsl(split_path.query, keep_blank_values=True):
            query_keys.add(key)
        if params:
            for key, value in params.items():
                if value is not None:
                    query_keys.add(str(key))
        if "q" in query_keys:
            return "FINDER"
        if "ids" in query_keys:
            return "BATCH_GET"
        return None


def _safe_json(response: httpx.Response) -> dict[str, Any]:
    try:
        payload = response.json()
    except Exception:
        return {}
    return payload if isinstance(payload, dict) else {}


POST_URN_RE = re.compile(r"urn:li:(share|ugcPost):[0-9]+")


def normalize_post_urn(value: str) -> str:
    cleaned = unquote(value.strip())
    match = POST_URN_RE.search(cleaned)
    if match is None:
        raise ValueError("Unable to determine LinkedIn post URN")
    return match.group(0)


def format_member_post_analytics_entity(entity_urn: str) -> str:
    normalized = normalize_post_urn(entity_urn)
    if normalized.startswith("urn:li:share:"):
        prefix = "share"
    elif normalized.startswith("urn:li:ugcPost:"):
        prefix = "ugc"
    else:  # pragma: no cover - kept defensive around future URN variants
        raise ValueError("Unsupported LinkedIn post URN type")
    return f"({prefix}:{quote(normalized, safe='')})"


def _engagement_api_version(api_version: str) -> str:
    return max(api_version, DEFAULT_API_VERSION)


def next_start_from_paging(paging: Any) -> int | None:
    if not isinstance(paging, Mapping):
        return None
    links = paging.get("links")
    if not isinstance(links, list):
        return None
    for link in links:
        if not isinstance(link, Mapping) or link.get("rel") != "next":
            continue
        href = link.get("href")
        if not isinstance(href, str):
            continue
        query = dict(parse_qsl(urlsplit(href).query, keep_blank_values=True))
        start = query.get("start")
        if start is not None and start.isdigit():
            return int(start)
    return None
