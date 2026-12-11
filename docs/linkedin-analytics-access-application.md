# LinkedIn-Tools und API-Zugriff

Welche App, Seitenrolle und Scopes du brauchst und wie du den ersten Abruf prüfst, steht in der [Einrichtungsanleitung](../README.md). Hier findest du die Datenquellen und die Grenzen der einzelnen Tools.

## Persönliches Profil

| Tool | Datenquelle | Verwendung |
| --- | --- | --- |
| `list_member_posts` | Portability · `memberSnapshotData` | Eigene veröffentlichte Beiträge aus `MEMBER_SHARE_INFO` mit Text, Datum und Link lesen. `published_after` und `limit` begrenzen die Ausgabe. |
| `analyze_member_posts` | Portability · derselbe Snapshot | Anzahl, Textlängen, Hashtags, Erwähnungen und häufige Wörter auswerten. Mit `include_posts: false` erhältst du nur die Zusammenfassung. |
| `match_drafts_to_member_posts` | Portability · derselbe Snapshot | Übergebene Entwurfstexte (`drafts`) mit veröffentlichten Beiträgen abgleichen. Die Entwürfe lieferst du selbst. |
| `list_snapshot_domains` | Portability · `memberSnapshotData` | Verfügbare Datenbereiche und die Anzahl ihrer Einträge prüfen, etwa bei einem leeren Export. |
| `get_member_analytics` | Analytics · `memberCreatorPostAnalytics` | Kennzahlen über alle eigenen Beiträge abfragen. LinkedIn berechnet die Gesamtreichweite über die Beiträge hinweg. |
| `get_member_post_analytics` | Analytics · `memberCreatorPostAnalytics` | Kennzahlen eines eigenen Beitrags mit bestätigter `urn:li:share:…` oder `urn:li:ugcPost:…` abrufen. Eine reine Activity-ID reicht dafür nicht. |
| `get_member_follower_statistics` | Analytics · `memberFollowersCount` | Ohne Datumsgrenzen die Followerzahl lesen, mit Datumsgrenzen die täglichen Werte. Erfordert `r_member_profileAnalytics`. |
| `enrich_member_posts_with_engagement` | Portability und Analytics | Exportierte Texte mit den Kennzahlen derselben Person zusammenführen. Beide Verbindungen mit demselben Mitglied autorisieren. |

LinkedIn liefert die persönlichen Beitragstexte im Snapshot. Nach der ersten Zustimmung kann die Aufbereitung dauern. Über `include_raw: true` in `list_member_posts` lassen sich die Originalfelder prüfen. Für persönliche Texte über die separate Posts API wäre der eingeschränkt verfügbare Scope `r_member_social` nötig. Für die hier verwendete Portability-Verbindung genügt der Member-Scope. [Member Snapshot](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/member-snapshot-api) · [Snapshot-Domänen](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/snapshot-domain) · [Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api)

### Zeitraum und Kennzahlen

Für persönliche Post-Kennzahlen akzeptieren beide Analytics-Tools `start_date`, `end_date` und `aggregation`. Der erste Tag ist eingeschlossen, der Endtag ist exklusiv. Ohne Datumsgrenzen fragt der Server Lifetime-Werte ab. Dieses Beispiel liefert die täglichen Impressionen über alle eigenen Beiträge im November 2026.

```text
get_member_analytics {"metric_types":["IMPRESSION"],"aggregation":"DAILY","start_date":"2026-11-01","end_date":"2026-12-01"}
```

- **Gesamtwerte.** `TOTAL` ist der Standard. `data.metrics_by_type` enthält pro ausgewählter Kennzahl den gelieferten Wert. Standardmässig werden `IMPRESSION`, `MEMBERS_REACHED`, `RESHARE`, `REACTION` und `COMMENT` abgefragt.
- **Weitere Kennzahlen.** Über `metric_types` kannst du `POST_SAVE`, `POST_SEND`, `LINK_CLICKS`, `PREMIUM_CTA_CLICKS`, `FOLLOWER_GAINED_FROM_CONTENT` oder `PROFILE_VIEW_FROM_CONTENT` auswählen.
- **Tageswerte.** `DAILY` liefert die Zeitreihe unter `data.series_by_type`. Für Reichweite, Linkklicks, gewonnene Follower:innen und Profilaufrufe aus Beiträgen sind nur Gesamtwerte verfügbar. Beim einzelnen Beitrag gilt das auch für Impressionen. Ohne explizite Metrikauswahl fragt der Server nur unterstützte Tageswerte ab. [Member Post Statistics](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/post-statistics) · [Member Follower Statistics](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/members/follower-statistics)

### Mehrere Beiträge und Reaktionen

Beim Zusammenführen fragt der Server standardmässig für bis zu fünf Beiträge je fünf Kennzahlen ab. Ein kleiner Test ist `enrich_member_posts_with_engagement {"limit":1,"analytics_metric_types":["IMPRESSION"]}`. `max_api_calls` begrenzt die HTTP-Versuche für die Kennzahlen und Social Metadata pro Tool-Aufruf, einschliesslich Wiederholungen (Standard 50, Maximum 100). OAuth und Snapshot werden separat abgerufen. Jeder Tool-Aufruf verbraucht dasselbe tägliche LinkedIn-Kontingent der App.

`get_post_social_metadata` liefert Reaktions- und Kommentarzusammenfassungen zu einem Beitrag. Für das Lesen persönlicher Beiträge verlangt LinkedIn dafür den separat eingeschränkten Scope `r_member_social_feed`. Für Seitenbeiträge ist `r_organization_social_feed` an eine zulässige Seitenrolle gebunden. Ergänze den passenden Scope in der Analytics-Verbindung nur bei entsprechender Freigabe. Im Sammelabruf wird dieser Endpunkt erst mit `include_social_metadata: true` verwendet. Für reine Reaktions- und Kommentaranzahlen eigener Beiträge kannst du über `r_member_postAnalytics` die Kennzahlen `REACTION` und `COMMENT` abfragen. [Social Metadata API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/social-metadata-api)

Fehlen bei einem Beitrag Kennzahlen, prüfe `engagement_errors`. Vorhandene Texte und bereits gelieferte Werte bleiben für die Auswertung verfügbar. `null` kennzeichnet einen fehlenden Wert. Ein HTTP 429 stoppt weitere Kennzahlenabfragen dieses Aufrufs.

## Unternehmensseite

| Tool | Endpunkt | Was du übergibst |
| --- | --- | --- |
| `find_organization` | `organizations` | Den Teil der LinkedIn-Seiten-URL nach `/company/` als `vanity_name`. |
| `list_organization_posts` | `posts` | Die ermittelte `organization_urn`. Die Ausgabe enthält veröffentlichte Feed-Beiträge in absteigender Erstellungsreihenfolge. |
| `get_organization_share_statistics` | `organizationalEntityShareStatistics` | `organization_urn` für das Seitentotal, zusätzlich `post_urn` für genau einen Seitenbeitrag. |

`count` ist die Seitengrösse. Der Server filtert unveröffentlichte Beiträge und Direct Sponsored Content aus. Wenn `data.next_start` gesetzt ist, übergib diesen Wert als `start` der nächsten Abfrage, auch wenn die gefilterte Liste leer war. Die Statistik umfasst organische Aktivität der letzten zwölf Monate. [Organization Lookup](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/organization-lookup-api) · [Organization Share Statistics](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/share-statistics)

## OAuth, API-Versionen und Betriebsparameter

`login {}` und `logout {}` verwenden standardmässig Portability. Mit `{"connection":"analytics"}` wählst du die Community-Management-Verbindung. `auth_status {}` zeigt beide Zustände. Bei einer neuen Client ID musst du dich neu anmelden. Bestehende Installationen mit einer bereits für beide Produkte berechtigten App können die erste Verbindung weiterverwenden. Dazu müssen die genehmigten Analytics-Scopes in `LINKEDIN_SCOPES` stehen und die zweite App unkonfiguriert sein.

| Variable | Standard oder Bedeutung |
| --- | --- |
| `LINKEDIN_API_VERSION` | Standard für Marketing-Aufrufe ist `202610`. Der Server verwendet für diese Abfragen mindestens diese Version. Member Snapshot verwendet fest `202312`. |
| `LINKEDIN_RESTLI_PROTOCOL_VERSION` | `2.0.0` |
| `LINKEDIN_TIMEOUT_SECONDS`, `LINKEDIN_MAX_RETRIES` | 30 Sekunden HTTP-Timeout und höchstens 3 Wiederholungen |
| `LINKEDIN_OAUTH_TIMEOUT_SECONDS` | 300 Sekunden für den Browser-Login |
| `LINKEDIN_OAUTH_FLOW`, `LINKEDIN_ANALYTICS_OAUTH_FLOW` | Je Verbindung `authorization_code` mit Client Secret, sonst `native_pkce` bei dafür zugelassener App |
| `LINKEDIN_TOKEN_FILE`, `LINKEDIN_ANALYTICS_TOKEN_FILE` | Standardmässig `tokens.json` und `tokens.analytics.json` in `~/.flin-linkedin-posts-mcp/`. Bei zwei Apps müssen die Dateien verschieden sein. |

Bei `426 NONEXISTENT_VERSION` prüfe den gemeldeten Endpunkt und die laufende Version mit `auth_status {}`. Für den Snapshot muss der Server `202312` senden. Für Marketing-Endpunkte prüfe die von LinkedIn unterstützten Versionen. [Member Snapshot](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/shared/member-snapshot-api) · [Versionstabelle für Marketing APIs](https://learn.microsoft.com/en-us/linkedin/marketing/integrations/migrations)

## Nachweis für den Standard Tier

Dokumentiere, welche der obigen Abfragen dein produktiver Anwendungsfall tatsächlich verwendet. Die Demo für LinkedIn sollte die Autorisierung und einen erfolgreichen Abruf je beantragtem Anwendungsfall zeigen. Für eine Seitenanalyse eignen sich Seiten-ID, veröffentlichter Beitrag und dessen organische Kennzahlen. Verwende ein dafür berechtigtes Konto und beschreibe den tatsächlichen Datenfluss, einschliesslich der Verarbeitung im verwendeten MCP-Client. [LinkedIn App Review](https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review) · [Developer AI Policy](https://learn.microsoft.com/en-us/linkedin/marketing/developer-ai-policy)
