# flin-linkedin-posts-mcp

`flin-linkedin-posts-mcp` is a local MCP server for reading personal LinkedIn posts and analyzing the organic posts of a company Page you administer.

It uses LinkedIn member OAuth login and the Member Data Portability API. Each user runs the MCP locally, signs into their own LinkedIn account in the system browser, and stores their token on their own machine.

The MCP supports two login flows:

- Regular 3-legged OAuth with a client secret. This is the recommended local setup for most LinkedIn Developer apps.
- Native OAuth PKCE. This does not require a client secret, but LinkedIn must explicitly enable the Native PKCE protocol for your app.

## Important Access Requirement

This MCP does not bypass LinkedIn API approval. Each user should create their own LinkedIn Developer app with access to Member Data Portability API (Member) and the `r_dma_portability_self_serve` permission. Without that product/scope, LinkedIn returns `403 ACCESS_DENIED` for `memberSnapshotData`.

Native PKCE is a separate LinkedIn app capability. If LinkedIn shows `Not enough permissions to access Native PKCE protocol`, use the regular 3-legged OAuth setup below or ask LinkedIn to enable Native PKCE for the app.

Relevant LinkedIn docs:

- 3-legged OAuth: https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow
- Native OAuth PKCE: https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow-native
- Member Snapshot API: https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/member-snapshot-api
- Snapshot domains: https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/snapshot-domain
- API access overview: https://learn.microsoft.com/en-us/linkedin/shared/authentication/getting-access

## Features

- Browser-based LinkedIn login with regular OAuth or native PKCE
- Local token storage outside the repository
- Auth status and logout tools
- Snapshot domain count/debug tool
- Authenticated member post/share listing from `MEMBER_SHARE_INFO`
- Post analysis for counts, text length, hashtags, mentions, and top terms
- Best-effort extraction of engagement counters when they are present in snapshot rows
- Draft-to-published matching based on provided draft texts
- Optional engagement enrichment via LinkedIn `socialMetadata` and `memberCreatorPostAnalytics`

## MCP Tools

1. `auth_status`
2. `login`
3. `logout`
4. `list_snapshot_domains`
5. `list_member_posts`
6. `analyze_member_posts`
7. `match_drafts_to_member_posts`
8. `get_post_social_metadata`
9. `get_member_post_analytics`
10. `get_member_analytics`
11. `get_member_follower_statistics`
12. `enrich_member_posts_with_engagement`
13. `find_organization`
14. `list_organization_posts`
15. `get_organization_share_statistics`

## Company Page analytics (0.4.0+)

Use the Community Management (analytics) connection. For flin, pass the vanity name `flin-agency` to `find_organization`. Use the returned `organization_urn` for `list_organization_posts` and `get_organization_share_statistics`. If you already know the Page URN, you can use it directly.

The post finder requires `r_organization_social`. Page lookup and organic share statistics use `rw_organization_admin` and the statistics endpoint requires the authenticated Page administrator. The server issues GET requests to all three endpoints. Add the approved scopes to the analytics connection and run `login {"connection":"analytics"}` again. In Claude Desktop, use the existing **Analytics app: permissions** field. Keep your approved personal analytics scopes too. If the field was empty, include the personal default `r_member_postAnalytics` when adding the Page scopes. Restart the server to load the new settings.

The post list is ordered by creation time. It excludes unpublished and direct-sponsored posts. Pass the returned `data.next_start` as `start` to continue, including when a page has been filtered to zero posts. Statistics are organic and cover LinkedIn’s rolling 12-month reporting window. Supply the exact `post_urn` from the list for one post, or omit it for the Page aggregate. A missing statistics row is returned as `null`; an explicit zero from LinkedIn is preserved.

[Unternehmensseite in Claude Desktop auswerten](docs/claude-desktop-macos.md#linkedin-unternehmensseite-auswerten) · [LinkedIn Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api) · [LinkedIn share statistics](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/share-statistics)


## Two LinkedIn connections (0.3.2+)

Version 0.3.2 introduces separate Portability and Community Management credentials and automatic stable PyPI updates at server startup. Import a 0.3.2 or newer MCPB once to obtain the new configuration fields and launcher, then restart the server. Subsequent server updates are picked up at restart without another import; configuration-form changes still require a new MCPB.

- **Portability** supplies post text, dates and links through the existing app and token.
- **Analytics** supplies metrics through a second Community Management app with `r_member_postAnalytics`.
- Authenticate the **same LinkedIn member** in both connections. The server does not compare app-scoped member IDs. LinkedIn checks ownership on each analytics request; an ownership error is returned rather than treated as zero engagement.
- The analytics permission does not grant post-content access through the Posts API; that requires the separately restricted `r_member_social` permission.

Use `login {"connection":"analytics"}` for the second login. `login {}` continues to use portability. `auth_status {}` includes both local connection states; it does not prove API approval. `logout {"connection":"analytics"}` removes only the second token. Explicit `auth_status {"connection":"analytics"}` inspects that connection on its own.

See [activation and live verification](docs/linkedin-analytics-access-application.md).

## Personal analytics with Community Management access

The Development tier supports the personal analytics tools when the app has the relevant permissions and the member has consented through `login {"connection":"analytics"}`. Product approval does not update an existing token automatically.

- `get_member_post_analytics`: metrics for one confirmed `share`/`ugcPost` URN.
- `get_member_analytics`: LinkedIn's aggregate metrics across your posts, including deduplicated reach; no post URN or portability login needed.
- Both accept `metric_types`, `start_date`, `end_date` (exclusive), and `aggregation: "TOTAL"` or `"DAILY"`. Dates use `YYYY-MM-DD`; omit them for lifetime results. Totals are in `metrics_by_type`, daily points with their original date ranges in `series_by_type`. Missing data stays missing.
- `get_member_follower_statistics`: lifetime follower count or daily follower statistics with the same date filters; requires `r_member_profileAnalytics`. The original response is preserved under `statistics`.
- Daily metrics exclude reach, link clicks, follower gains and profile views; single-post daily impressions are also unsupported. Daily defaults automatically select supported metrics. Explicit unsupported combinations are rejected before any API request.

For a low-quota first check, call `get_member_analytics {"metric_types":["IMPRESSION"],"start_date":"2026-11-01","end_date":"2026-11-21"}`. For a single post, add its confirmed `post_urn` and use `get_member_post_analytics`.

Each selected metric costs one API request plus retries, including aggregate requests. Aggregate requests avoid one request per post and metric. The Development tier allows 100 calls/member/day and 500 calls/app/day; these tools use GET/FINDER only, never BATCH_GET. A 429 stops the invocation immediately. The per-invocation safety budget does not track daily usage. See the [activation guide](docs/linkedin-analytics-access-application.md) for permissions and live verification.

## Configuration

Required for login:

- `LINKEDIN_CLIENT_ID`: LinkedIn Developer app client ID

Recommended for regular 3-legged OAuth:

- `LINKEDIN_CLIENT_SECRET`: LinkedIn Developer app client secret. If set, `LINKEDIN_OAUTH_FLOW` defaults to `authorization_code`.
- `LINKEDIN_REDIRECT_URI`: exact local callback URI registered in the LinkedIn app, for example `http://127.0.0.1:63141/callback`.

Optional:

- `LINKEDIN_OAUTH_FLOW`: `authorization_code` or `native_pkce`. Defaults to `authorization_code` when `LINKEDIN_CLIENT_SECRET` is set, otherwise `native_pkce`.
- `LINKEDIN_SCOPES`: defaults to `r_dma_portability_self_serve`
- `LINKEDIN_API_VERSION`: defaults to `202610` for Marketing API requests; engagement requests use at least `202610`. Member Snapshot requests always use `202312`.
- `LINKEDIN_RESTLI_PROTOCOL_VERSION`: defaults to `2.0.0`
- `LINKEDIN_TIMEOUT_SECONDS`: defaults to `30`
- `LINKEDIN_MAX_RETRIES`: defaults to `3`
- `LINKEDIN_OAUTH_TIMEOUT_SECONDS`: defaults to `300`
- `LINKEDIN_TOKEN_FILE`: defaults to `~/.flin-linkedin-posts-mcp/tokens.json`

Optional second-app configuration (leave all fields empty until ready):

- `LINKEDIN_ANALYTICS_CLIENT_ID`: Community Management app ID.
- `LINKEDIN_ANALYTICS_CLIENT_SECRET`: second app secret for regular OAuth.
- `LINKEDIN_ANALYTICS_REDIRECT_URI`: registered callback, e.g. `http://127.0.0.1:63142/callback`.
- `LINKEDIN_ANALYTICS_SCOPES`: defaults to `r_member_postAnalytics`. Add `r_member_profileAnalytics` for follower statistics if approved, then log into analytics again. Available as an optional desktop setting; leaving it empty keeps the default.
- `LINKEDIN_ANALYTICS_OAUTH_FLOW`: inferred from the second secret, independently of the first app.
- `LINKEDIN_ANALYTICS_TOKEN_FILE`: defaults to a sibling of the first token file, normally `tokens.analytics.json`. The two token files must differ.

New tokens are bound to the app ID. Changing an app ID requires login again. The first app's existing tokens remain compatible. Approved installations that already have a member analytics scope on the first app can continue using one connection when no second app is configured.

Additional LinkedIn access may be required for engagement enrichment:

- `socialMetadata` access for comment and reaction summaries
- `r_member_postAnalytics` for member post impressions, reach, reactions, comments, and reshares

The Marketing API default remains the supported October 2026 version (`202610`).
The [Member Snapshot API](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/member-snapshot-api)
only supports `202312`. Post listing, analysis, draft matching, and snapshot-domain discovery
always use that version, regardless of `LINKEDIN_API_VERSION`. The Marketing API version
calendar does not apply to this endpoint. Engagement requests use `202610` when configured
with an older version, and preserve newer explicit versions.
Check the [LinkedIn migration table](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/migrations)
when upgrading. API version updates do not grant additional OAuth permissions.

See `docs/linkedin-analytics-access-application.md` for Community Management API application steps,
request copy, privacy-policy notes, and the MCP configuration to use after LinkedIn approves
`r_member_postAnalytics`.

The MCP intentionally does not require `LINKEDIN_ACCESS_TOKEN` anymore. Tokens are created through the `login` tool.

## LinkedIn Developer App Setup

1. Create or open a LinkedIn Developer app.
2. Add/obtain access to `Member Data Portability API (Member)`.
3. Make sure the app can request `r_dma_portability_self_serve`.
4. For regular 3-legged OAuth, add an exact loopback redirect URL in the app's Auth tab, for example `http://127.0.0.1:63141/callback`.
5. Set `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`, and `LINKEDIN_REDIRECT_URI` to the same redirect URL.
6. For native PKCE only, ask LinkedIn to enable Native PKCE OAuth for the app, omit `LINKEDIN_CLIENT_SECRET`, and configure loopback redirect URIs as LinkedIn requires.

## Claude Desktop on macOS: installable extension

Download the `.mcpb` file from [GitHub Releases](https://github.com/flin-agency/flin-linkedin-posts-mcp/releases/latest) and install it in Claude Desktop's Extensions settings. The extension prompts for your LinkedIn app credentials; the client secret is marked sensitive. A current Claude Desktop with MCPB 0.4 / UV support manages Python. The extension fetches the latest stable server from PyPI at every server start; restarting Claude applies new server releases without reinstalling the extension.

[Schritt-für-Schritt-Anleitung auf Deutsch](docs/claude-desktop-macos.md) · [Security review](docs/security-review-2026-11-06.md) · [Security model](SECURITY.md)

The LinkedIn API approval described above is still required. Releases include `SHA256SUMS`; the bundle is unsigned.

## Claude Desktop Configuration (manual alternative)

For automatic stable PyPI updates at each start (requires `uv`):

```json
{
  "mcpServers": {
    "flin-linkedin-posts-mcp": {
      "command": "uvx",
      "args": ["--refresh", "--prerelease", "disallow", "flin-linkedin-posts-mcp@latest"],
      "env": {
        "LINKEDIN_CLIENT_ID": "<YOUR_LINKEDIN_CLIENT_ID>",
        "LINKEDIN_CLIENT_SECRET": "<YOUR_LINKEDIN_CLIENT_SECRET>",
        "LINKEDIN_REDIRECT_URI": "http://127.0.0.1:63141/callback",
        "LINKEDIN_SCOPES": "r_dma_portability_self_serve",
        "LINKEDIN_API_VERSION": "202610"
      }
    }
  }
}
```

For local development from this repository:

```json
{
  "mcpServers": {
    "flin-linkedin-posts-mcp": {
      "command": "uv",
      "args": ["run", "flin-linkedin-posts-mcp"],
      "cwd": "/path/to/flin-linkedin-posts-mcp",
      "env": {
        "LINKEDIN_CLIENT_ID": "<YOUR_LINKEDIN_CLIENT_ID>",
        "LINKEDIN_CLIENT_SECRET": "<YOUR_LINKEDIN_CLIENT_SECRET>",
        "LINKEDIN_REDIRECT_URI": "http://127.0.0.1:63141/callback",
        "LINKEDIN_SCOPES": "r_dma_portability_self_serve",
        "LINKEDIN_API_VERSION": "202610"
      }
    }
  }
}
```

After adding the config, restart the MCP host and call:

1. `auth_status`
2. `login`
3. `list_snapshot_domains`
4. `list_member_posts` or `analyze_member_posts`
5. `match_drafts_to_member_posts` if you want to compare draft text to published posts
6. `get_post_social_metadata`, `get_member_post_analytics`, or `enrich_member_posts_with_engagement` if your LinkedIn app has the required engagement scopes

## Local Development

```bash
python3 -m pip install -e '.[dev]'
pytest -q
ruff check .
```

## Packaging

Build the desktop bundle with `python scripts/build_mcpb.py` after `uv lock --check`. Only the launcher, minimal dependency-free project metadata, and allowlisted documentation enter `dist/desktop/`; a SHA-256 checksum accompanies the archive. The runtime server comes from PyPI and is intentionally not fixed by the repository lockfile. See [release requirements](docs/releasing.md): every version release must publish both PyPI distributions and a new desktop bundle through the Release workflow.

```bash
python3 -m build
```

The package entry point is:

```bash
flin-linkedin-posts-mcp
```

## Troubleshooting

- `LINKEDIN_CLIENT_ID is required before running login`: set `LINKEDIN_CLIENT_ID` in the MCP config.
- `Not enough permissions to access Native PKCE protocol`: the LinkedIn app does not have Native PKCE enabled. Set `LINKEDIN_CLIENT_SECRET` and `LINKEDIN_REDIRECT_URI` to use regular 3-legged OAuth, or ask LinkedIn to enable Native PKCE for the app.
- `LINKEDIN_REDIRECT_URI is required when LINKEDIN_OAUTH_FLOW=authorization_code`: add the same exact local callback URL to the LinkedIn app's Auth tab and to the MCP config.
- `403 ACCESS_DENIED` for `partnerApiMemberSnapshotData`: the LinkedIn Developer app/token likely does not have Member Data Portability API access or `r_dma_portability_self_serve`.
- `LinkedIn token has expired`: run `login` again. If LinkedIn issued a refresh token, the MCP attempts a refresh automatically before requiring login.
- `Timed out waiting for LinkedIn OAuth callback`: rerun `login` and complete the browser flow within `LINKEDIN_OAUTH_TIMEOUT_SECONDS`.
- `403 ACCESS_DENIED` on `socialMetadata` or `memberCreatorPostAnalytics`: the LinkedIn app/token does not have the extra engagement permissions needed for those tools.
- `426 NONEXISTENT_VERSION` on `memberSnapshotData`: upgrade to `0.2.9` or later and restart the MCP host. Version `0.2.8` incorrectly sent the Marketing API version to the snapshot endpoint; the fix pins snapshot requests to `202312`.

## Notes

- The MCP reads only the authenticated member's own snapshot data.
- It does not support arbitrary-author LinkedIn post lookup.
- `MEMBER_SHARE_INFO` is snapshot/export-style data, so field names can vary. The normalizer is intentionally tolerant and keeps `include_raw=true` available for debugging.
- LinkedIn's portability data for `Shares` is documented around fields like date, link, commentary, media URL, and visibility. Likes, comments, and impressions are exposed only if they appear in the snapshot payload returned for that member.
- Saved LinkedIn drafts are not exposed as a documented portability snapshot domain here. `match_drafts_to_member_posts` compares draft texts you already have against published posts; it does not fetch drafts from LinkedIn.
- `analyze_member_posts` can return very large payloads when `include_posts=true`. Use `post_limit` to cap the embedded `posts` list, or set `include_posts=false` when you only need aggregate metrics.
- `enrich_member_posts_with_engagement` keeps export discovery and engagement lookup separate. It fetches exported posts first, derives post URNs, then merges in `socialMetadata` and analytics where available.
- Bulk enrichment defaults to five posts and five base metrics. `max_api_calls` defaults to 50 and caps engagement HTTP attempts, including retries, for that invocation. It is not a persistent daily quota and excludes portability/OAuth calls. Reduce `limit` or the metric selection if the estimated request exceeds the budget. Monitor LinkedIn's daily quota across all sessions and clients.
- `include_social_metadata` defaults to `false`: analytics approval does not grant social metadata access. Explicit social enrichment uses individual GETs, not BATCH_GET (unavailable in Development tier).
- Analytics additionally accepts `POST_SAVE`, `POST_SEND`, `LINK_CLICKS`, `PREMIUM_CTA_CLICKS`, `FOLLOWER_GAINED_FROM_CONTENT`, and `PROFILE_VIEW_FROM_CONTENT` through `metric_types` / `analytics_metric_types`. Defaults remain the five base metrics to conserve quota.
- Bulk lookups stop querying an endpoint on authentication or permission errors. A rate-limit response stops further engagement requests across both endpoints. Post content and completed metrics are retained with per-post `engagement_errors`. Missing metrics remain `null`; genuine zero counts remain `0`.
- A confirmed `urn:li:share:...` or `urn:li:ugcPost:...` is required. Generic activity URLs/IDs are not guessed into another URN type. If a snapshot has no usable URN, enrichment returns an explicit error and preserves its text. A supplied, confirmed URN can still be tested with `get_member_post_analytics`.
- Analytics currently returns lifetime totals for single posts. Date-range, daily, aggregated-member and video analytics are not yet exposed by these tools.
