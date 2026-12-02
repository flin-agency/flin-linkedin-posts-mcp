"""Read published company Page posts and organic statistics through Community Management."""
from __future__ import annotations

from datetime import UTC, datetime
import re
from typing import Any

from ..config import DEFAULT_API_VERSION, LinkedInPostsSettings
from ..errors import LinkedInAPIError
from ..linkedin_client import LinkedInClient, POST_URN_RE, RequestBudget, next_start_from_paging
from .common import as_int, build_ok_response, with_linkedin_client


ORGANIZATION_PATTERN = r"^urn:li:organization:[1-9][0-9]*$"
VANITY_PATTERN = r"^[A-Za-z0-9][A-Za-z0-9-]*$"


def _organization_urn(arguments: dict[str, Any]) -> str:
    urn = arguments.get("organization_urn")
    if not isinstance(urn, str) or not re.fullmatch(ORGANIZATION_PATTERN, urn):
        raise ValueError("organization_urn must be a company Page URN from find_organization")
    return urn


def _elements(payload: dict[str, Any]) -> list[dict[str, Any]]:
    rows = payload.get("elements")
    if not isinstance(rows, list) or not all(isinstance(row, dict) for row in rows):
        raise LinkedInAPIError("Unexpected LinkedIn Page response: expected an elements array")
    return rows


def find_organization(
    client: LinkedInClient | None, settings: LinkedInPostsSettings, arguments: dict[str, Any],
) -> dict[str, Any]:
    vanity_name = arguments.get("vanity_name")
    if not isinstance(vanity_name, str) or not re.fullmatch(VANITY_PATTERN, vanity_name):
        raise ValueError("vanity_name must be the name after /company/ in the Page URL, e.g. flin-agency")

    def collect(api: LinkedInClient) -> dict[str, Any]:
        pages = []
        for row in _elements(api.find_organization(vanity_name)):
            urn = f"urn:li:organization:{row.get('id')}"
            slug = row.get("vanityName")
            if not isinstance(slug, str) or slug.casefold() != vanity_name.casefold():
                continue
            if re.fullmatch(ORGANIZATION_PATTERN, urn):
                pages.append({"organization_urn": urn, "name": row.get("localizedName"), "vanity_name": slug})
        return build_ok_response(data=pages, api_version=max(settings.api_version, DEFAULT_API_VERSION),
                                 request_id=api.last_request_id)

    return with_linkedin_client(client=client, settings=settings, callback=collect, connection="analytics",
                                required_scope="rw_organization_admin", budget=RequestBudget(4))


def list_organization_posts(
    client: LinkedInClient | None, settings: LinkedInPostsSettings, arguments: dict[str, Any],
) -> dict[str, Any]:
    organization = _organization_urn(arguments)
    start = as_int(arguments.get("start"), parameter_name="start", default=0, minimum=0, maximum=2**31 - 1)
    count = as_int(arguments.get("count"), parameter_name="count", default=10, minimum=1, maximum=100)

    def collect(api: LinkedInClient) -> dict[str, Any]:
        payload = api.get_organization_posts(organization, start, count)
        posts = []
        for row in _elements(payload):
            if row.get("author") != organization or row.get("lifecycleState") != "PUBLISHED":
                continue
            ad_context = row.get("adContext") or {}
            distribution = row.get("distribution") or {}
            if ad_context.get("isDsc") or distribution.get("feedDistribution") == "NONE":
                continue
            post_urn = row.get("id")
            if not isinstance(post_urn, str) or not POST_URN_RE.fullmatch(post_urn):
                continue
            published = row.get("publishedAt")
            posts.append({
                "post_urn": post_urn,
                "url": f"https://www.linkedin.com/feed/update/{post_urn}/",
                "text": row.get("commentary"),
                "published_at": datetime.fromtimestamp(published / 1000, UTC).isoformat()
                if isinstance(published, int) else None,
            })
        next_start = next_start_from_paging(payload.get("paging"))
        if next_start is not None and next_start <= start:
            raise LinkedInAPIError("LinkedIn Page post pagination did not advance")
        return build_ok_response(
            data={"organization_urn": organization, "posts": posts, "next_start": next_start},
            next_after=str(next_start) if next_start is not None else None, has_next=next_start is not None,
            api_version=max(settings.api_version, DEFAULT_API_VERSION), request_id=api.last_request_id,
        )

    return with_linkedin_client(client=client, settings=settings, callback=collect, connection="analytics",
                                required_scope="r_organization_social", budget=RequestBudget(4))


def get_organization_share_statistics(
    client: LinkedInClient | None, settings: LinkedInPostsSettings, arguments: dict[str, Any],
) -> dict[str, Any]:
    organization = _organization_urn(arguments)
    post = arguments.get("post_urn")
    if "post_urn" in arguments and (not isinstance(post, str) or not POST_URN_RE.fullmatch(post)):
        raise ValueError("post_urn must be a share or ugcPost URN from list_organization_posts")

    def collect(api: LinkedInClient) -> dict[str, Any]:
        rows = _elements(api.get_organization_share_statistics(organization, post))
        statistics = None
        for row in rows:
            if row.get("organizationalEntity") == organization and (row.get("share") or row.get("ugcPost")) == post:
                statistics = row.get("totalShareStatistics")
                break
        return build_ok_response(
            data={"organization_urn": organization, "post_urn": post, "statistics": statistics},
            api_version=max(settings.api_version, DEFAULT_API_VERSION), request_id=api.last_request_id,
        )

    return with_linkedin_client(client=client, settings=settings, callback=collect, connection="analytics",
                                required_scope="rw_organization_admin", budget=RequestBudget(4))
