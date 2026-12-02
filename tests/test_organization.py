from urllib.parse import quote

import httpx
import pytest
import respx

from flin_linkedin_posts_mcp.auth import TokenRecord, TokenStore
from flin_linkedin_posts_mcp.config import load_config
from flin_linkedin_posts_mcp.dispatcher import dispatch_tool
from flin_linkedin_posts_mcp.errors import LinkedInPermissionError, LinkedInRateLimitError


ORG = "urn:li:organization:123"
SHARE = "urn:li:share:456"
UGC = "urn:li:ugcPost:789"
BASE = "https://api.linkedin.com/rest/"


@pytest.fixture
def settings(tmp_path):
    scopes = "r_organization_social rw_organization_admin"
    config = load_config({"LINKEDIN_TOKEN_FILE": str(tmp_path / "tokens.json"),
                          "LINKEDIN_ANALYTICS_CLIENT_ID": "community", "LINKEDIN_ANALYTICS_SCOPES": scopes})
    TokenStore(config.analytics.token_file).save(TokenRecord(access_token="page", expires_at=9999999999,
                                                           client_id="community", scope=scopes))
    return config


@respx.mock
def test_lookup_then_read_feed_and_organic_statistics(settings):
    lookup = respx.get(BASE + "organizations").respond(json={"elements": [
        {"id": 123, "localizedName": "flin", "vanityName": "flin-agency"}]})
    page = dispatch_tool("find_organization", {"vanity_name": "flin-agency"}, settings=settings)["data"][0]
    assert page == {"organization_urn": ORG, "name": "flin", "vanity_name": "flin-agency"}
    assert dict(lookup.calls.last.request.url.params) == {"q": "vanityName", "vanityName": "flin-agency"}
    post = {"author": ORG, "id": SHARE, "lifecycleState": "PUBLISHED", "publishedAt": 1735689600000,
            "commentary": "Our post", "distribution": {"feedDistribution": "MAIN_FEED"}}
    feed = respx.get(BASE + "posts").respond(json={"elements": [
        post, dict(post, adContext={"isDsc": True}), dict(post, lifecycleState="DRAFT"),
        dict(post, author="urn:li:person:123"), dict(post, distribution={"feedDistribution": "NONE"})],
        "paging": {"links": [{"rel": "next", "href": "/rest/posts?start=10"}]}})
    result = dispatch_tool("list_organization_posts", {"organization_urn": ORG}, settings=settings)
    assert result["paging"] == {"has_next": True, "next_after": "10"}
    assert result["data"]["next_start"] == 10
    item, = result["data"]["posts"]
    assert (item["post_urn"], item["text"], item["published_at"]) == (SHARE, "Our post", "2025-01-01T00:00:00+00:00")
    assert feed.calls.last.request.url.params["author"] == ORG
    assert feed.calls.last.request.url.params["sortBy"] == "CREATED"

    for urn, field in [(SHARE, "shares"), (UGC, "ugcPosts"), (None, None)]:
        row = {"organizationalEntity": ORG, "totalShareStatistics": {"clickCount": 0}}
        arguments = {"organization_urn": ORG}
        if urn is not None:
            arguments["post_urn"] = urn
            row["share" if urn == SHARE else "ugcPost"] = urn
        stats = respx.get(BASE + "organizationalEntityShareStatistics").respond(json={"elements": [row]})
        result = dispatch_tool("get_organization_share_statistics", arguments, settings=settings)
        assert result["data"]["statistics"] == {"clickCount": 0}
        query = stats.calls.last.request.url.query.decode()
        assert f"organizationalEntity={quote(ORG, safe='')}" in query
        if urn is not None:
            assert f"{field}=List({quote(urn, safe='')})" in query
        else:
            assert "List(" not in query
    for call in respx.calls:
        assert call.request.method == "GET"
        assert call.request.headers["Authorization"] == "Bearer page"
        assert call.request.headers["X-RestLi-Method"] == "FINDER"


@respx.mock
def test_missing_statistics_never_return_page_totals_for_a_post(settings):
    respx.get(BASE + "organizationalEntityShareStatistics").respond(json={"elements": [
        {"organizationalEntity": ORG, "totalShareStatistics": {"clickCount": 100}},
        {"organizationalEntity": "urn:li:organization:987", "share": SHARE, "totalShareStatistics": {"clickCount": 22}}]})
    result = dispatch_tool("get_organization_share_statistics", {"organization_urn": ORG, "post_urn": SHARE},
                           settings=settings)
    assert result["data"]["statistics"] is None


@respx.mock
def test_empty_filtered_page_can_be_followed(settings):
    route = respx.get(BASE + "posts").mock(side_effect=[
        httpx.Response(200, json={"elements": [], "paging": {"links": [{"rel": "next", "href": "?start=7"}]}}),
        httpx.Response(200, json={"elements": [], "paging": {"links": []}}),
    ])
    page = dispatch_tool("list_organization_posts", {"organization_urn": ORG}, settings=settings)
    end = dispatch_tool("list_organization_posts", {"organization_urn": ORG, "start": page["data"]["next_start"]},
                        settings=settings)
    assert route.calls.last.request.url.params["start"] == "7"
    assert end["paging"] == {"next_after": None, "has_next": False}


@respx.mock
def test_missing_grant_and_role_and_rate_limit(settings):
    route = respx.get(BASE + "posts").respond(403, json={"message": "Insufficient Page role"})
    with pytest.raises(LinkedInPermissionError, match="Page role"):
        dispatch_tool("list_organization_posts", {"organization_urn": ORG}, settings=settings)
    route.respond(429, json={"message": "Quota reached"})
    with pytest.raises(LinkedInRateLimitError):
        dispatch_tool("list_organization_posts", {"organization_urn": ORG}, settings=settings)
    TokenStore(settings.analytics.token_file).save(TokenRecord(access_token="personal", expires_at=9999999999,
                                scope="r_member_postAnalytics", client_id="community"))
    with pytest.raises(LinkedInPermissionError, match="r_organization_social"):
        dispatch_tool("list_organization_posts", {"organization_urn": ORG}, settings=settings)
    assert route.call_count == 2


@pytest.mark.parametrize(("tool", "args"), [
    ("find_organization", {"vanity_name": "../flin"}),
    ("list_organization_posts", {"organization_urn": "urn:li:person:123"}),
    ("list_organization_posts", {"organization_urn": ORG, "count": 101}),
    ("get_organization_share_statistics", {"organization_urn": ORG, "post_urn": "urn:li:activity:123"}),
    ("get_organization_share_statistics", {"organization_urn": ORG, "post_urn": ""}),
])
def test_invalid_page_arguments_rejected_before_http(settings, tool, args):
    with pytest.raises(ValueError):
        dispatch_tool(tool, args, settings=settings)
