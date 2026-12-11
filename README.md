# flin LinkedIn Posts MCP

Mit diesem lokalen MCP-Server kannst du deine eigenen LinkedIn-Beiträge lesen, ihre Reichweite auswerten und die organischen Beiträge einer Unternehmensseite analysieren, die du administrierst. Die Anmeldung läuft über LinkedIn im Browser. Der Server hat ausschliesslich lesende LinkedIn-Tools.

## Welchen API-Zugang brauchst du?

| Was möchtest du tun? | LinkedIn-Produkt und Verbindung | Benötigte OAuth-Berechtigung (Scope) |
| --- | --- | --- |
| Texte, Datum und Links deiner veröffentlichten Beiträge lesen | Member Data Portability API (Member) · `portability` | `r_dma_portability_self_serve` |
| Impressionen, Reichweite und Interaktionen deiner Beiträge auswerten, einzeln oder insgesamt | Community Management API · `analytics` | `r_member_postAnalytics` |
| Deine Followerzahl oder die tägliche Entwicklung abrufen | Community Management API · `analytics` | `r_member_profileAnalytics` |
| Veröffentlichte Beiträge einer Unternehmensseite mit bekannter Seiten-ID lesen | Community Management API · `analytics` | `r_organization_social` und eine passende Seitenrolle |
| Die Seiten-ID anhand des Namens finden oder organische Seiten- und Beitragsstatistiken abrufen | Community Management API · `analytics` | `rw_organization_admin`. Für Statistiken braucht das angemeldete Mitglied die Seitenrolle `ADMINISTRATOR`. |
| Optional Reaktionen nach Typ und Kommentarzusammenfassungen lesen | Community Management API · `analytics`, Endpunkt `socialMetadata` | `r_member_social_feed` für persönliche Beiträge (separate, eingeschränkte Freigabe) oder `r_organization_social_feed` für Seitenbeiträge mit passender Rolle. [Social Metadata API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/social-metadata-api) |

**Für eine Unternehmensseite** brauchst du `r_organization_social`, um Beiträge zu lesen. Mit `rw_organization_admin` kannst du die Seiten-ID ermitteln und die organischen Kennzahlen abrufen. **Für Text und Kennzahlen deiner persönlichen Beiträge** richtest du beide Verbindungen ein und meldest dich bei beiden mit demselben LinkedIn-Konto an. Für Kennzahlen allein genügt die Analytics-Verbindung.

## 1. LinkedIn-Apps einrichten

### Persönliche Beitragstexte über Portability

1. Erstelle für dein eigenes LinkedIn-Konto im Developer Portal unter **My apps → Create app** eine App. Wähle im Feld **LinkedIn Page** die von LinkedIn vorgegebene «Member Data Portability (Member) Default Company». Die Freigabe richtet sich an Mitglieder mit Profilstandort in der Schweiz oder im Europäischen Wirtschaftsraum. [Developer Portal](https://www.linkedin.com/developers/apps) · [Vorgegebene LinkedIn-Seite](https://www.linkedin.com/company/member-data-portability-member-default-company) · [Berechtigte Profilstandorte](https://www.linkedin.com/help/linkedin/answer/a6214075)
2. Öffne **Products → Member Data Portability API (Member) → Request access** und bestätige die Bedingungen. Sobald das Produkt unter **Added products** steht, prüfe unter **Auth → OAuth 2.0 scopes**, ob `r_dma_portability_self_serve` angeboten wird. [LinkedIns Anleitung für den Eigenzugriff](https://learn.microsoft.com/en-us/linkedin/dma/member-data-portability/member-data-portability-member/)
3. Öffne **Auth → Authorized redirect URLs for your app** und registriere `http://127.0.0.1:63141/callback`. Aus demselben Tab brauchst du anschliessend **Client ID** und **Client Secret**.

### Persönliche Kennzahlen und Unternehmensseiten über Community Management

1. Verwende eine bereits für Community Management freigegebene App. Für einen neuen Antrag erstelle eine **separate App ohne weitere API-Produkte**. Ordne sie deiner Unternehmensseite zu. Unter **Settings** findest du die App-Verifizierung. Eine Person mit Super-Admin-Rechten auf der Seite muss die Zuordnung über den Verifizierungslink bestätigen. [Developer Portal](https://www.linkedin.com/developers/apps) · [App mit einer Seite verknüpfen](https://www.linkedin.com/help/linkedin/answer/a548360) · [Vorgaben zur App-Auswahl](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/community-management-overview)
2. Beantrage unter **Products → Community Management API → Request access** den **Development Tier** für Entwicklung und Tests. Halte den eingetragenen Firmennamen, die Geschäftsadresse, eine verifizierbare geschäftliche E-Mail-Adresse, die Website, die Datenschutzerklärung und eine Beschreibung des Einsatzzwecks bereit. Für den produktiven Betrieb beantragst du nach der Development-Freigabe den **Standard Tier**. LinkedIn verlangt dafür unter anderem einen Prüfzugang und eine herunterladbare Bildschirmaufnahme der beantragten Funktionen. [Antrags- und Review-Anforderungen](https://learn.microsoft.com/en-us/linkedin/marketing/community-management-app-review) · [Zugriffsstufen](https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access)
3. Prüfe nach der Freigabe unter **Auth → OAuth 2.0 scopes** die Berechtigungen aus der Tabelle. Registriere in **dieser App** die Callback-URL `http://127.0.0.1:63142/callback` und verwende ihre eigene Client ID und ihr eigenes Client Secret. Die App-Verifizierung und die Seitenrolle des später angemeldeten Mitglieds werden separat geprüft. [Posts API](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/shares/posts-api) · [Seitenstatistiken und Rollen](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/share-statistics)

## 2. Mit dem MCP verbinden

Lade die macOS-Datei `.mcpb` aus dem aktuellen Release und öffne sie in Claude Desktop. Unter **Einstellungen → Erweiterungen → flin LinkedIn Posts** trägst du die Werte je App ein. Für den regulären OAuth-Login brauchst du jeweils das Client Secret. Native PKCE funktioniert nur, wenn LinkedIn es für die betreffende App freigeschaltet hat. [Download](https://github.com/flin-agency/flin-linkedin-posts-mcp/releases/latest) · [Installation auf macOS](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/docs/claude-desktop-macos.md) · [LinkedIn OAuth](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow)

| Feld in der Erweiterung | Portability app | Analytics app |
| --- | --- | --- |
| Client ID und Client Secret | Werte der Portability-App | Werte der Community-Management-App |
| OAuth callback URL | `http://127.0.0.1:63141/callback` | `http://127.0.0.1:63142/callback` |
| permissions | `r_dma_portability_self_serve` | Alle für deinen Anwendungsfall freigegebenen Scopes, durch Leerzeichen getrennt |

**Was ins Feld «Analytics app: permissions» gehört**

| Gewünschte Auswertung | Vollständiger Feldwert |
| --- | --- |
| Nur persönliche Post-Kennzahlen | `r_member_postAnalytics` (Standard bei leerem Feld) |
| Persönliche Post-Kennzahlen und Followerzahlen | `r_member_postAnalytics r_member_profileAnalytics` |
| Nur Unternehmensseite | `r_organization_social rw_organization_admin` |
| Persönliche Post-Kennzahlen und Unternehmensseite | `r_member_postAnalytics r_organization_social rw_organization_admin` |

Ein eigener Feldwert ersetzt den Standard. Wenn du zusätzlich Followerzahlen brauchst, ergänze den freigegebenen Scope `r_member_profileAnalytics`. Für reine Portability-Nutzung lässt du alle Analytics-Felder leer. Das Desktop-Formular verlangt eine Portability-Client-ID. Wenn du ausschliesslich eine Community-Management-App hast, verwende die [manuelle Konfiguration](#manuelle-konfiguration-mit-uvx).

Speichere die Einstellungen und starte den MCP-Server oder Claude Desktop neu. Führe danach im MCP-Client `login {"connection":"portability"}` für Beitragstexte oder `login {"connection":"analytics"}` für Kennzahlen und Seiten aus. Bestätige den Zugriff im Browser mit dem vorgesehenen Konto. Nach einer Scope-Erweiterung braucht die betroffene Verbindung eine neue Anmeldung.

## 3. Zugriff mit einem Datenabruf prüfen

`auth_status {}` zeigt unter `data.connections` die angeforderten Scopes (`requested_scopes`) und, sofern LinkedIn sie mitliefert, die Scopes des gespeicherten Tokens (`scope`). Für eine reine Analytics-Installation lies `data.connections.analytics`. Ein erfolgreicher Datenabruf prüft zusätzlich die Freigabe für den jeweiligen Endpunkt.

| Was prüfst du? | Tool-Aufruf im MCP-Client | Erwartetes Ergebnis |
| --- | --- | --- |
| Eigene Texte | `list_member_posts {"limit":1}` | `data` enthält höchstens einen eigenen veröffentlichten Beitrag aus dem Snapshot. |
| Eigene Kennzahlen | `get_member_analytics {"metric_types":["IMPRESSION"]}` | `data.metrics_by_type` enthält die von LinkedIn gelieferten Impressionen. Dafür brauchst du weder eine Post-ID noch einen Portability-Login. |
| Followerzahlen | `get_member_follower_statistics {}` | `data.statistics` enthält die Antwort für das angemeldete Mitglied. |

**Beispiel für eine Unternehmensseite.** Melde dich bei Analytics mit einem Konto an, das die gewünschte Seite administriert. Ersetze `dein-seitenname` durch den Teil der LinkedIn-Seiten-URL nach `/company/`. Verwende für die anschliessenden Aufrufe die vollständigen URNs (LinkedIn-IDs) aus den Antworten. Die Zahlen `123` und `456` sind Platzhalter.

1. `find_organization {"vanity_name":"dein-seitenname"}` liefert die Seiten-ID unter `data[0].organization_urn`.
2. `list_organization_posts {"organization_urn":"urn:li:organization:123","count":3}` liefert veröffentlichte Beiträge in `data.posts`, jeweils mit `post_urn`. Bei bekannter Seiten-ID kannst du hier einsteigen.
3. `get_organization_share_statistics {"organization_urn":"urn:li:organization:123","post_urn":"urn:li:share:456"}` liefert die organischen Kennzahlen eines Beitrags. Lasse `post_urn` für die Gesamtwerte der Seite weg. LinkedIn verwendet ein rollendes 12-Monats-Fenster. `statistics: null` bedeutet, dass LinkedIn keine passende Statistikzeile geliefert hat. Eine gemeldete Null bleibt `0`. [LinkedIn Share Statistics](https://learn.microsoft.com/en-us/linkedin/marketing/community-management/organizations/share-statistics)

## Wenn der Zugriff scheitert

| Symptom | Was du prüfen kannst |
| --- | --- |
| Produkt fehlt oder lässt sich im Portal nicht beantragen | Für Portability die vorgegebene Member-Seite und den Profilstandort prüfen. Für Community Management eine neue App ohne weitere Produkte mit der verifizierten Unternehmensseite verwenden. |
| `unauthorized_scope_error` beim Login | Vergleiche jeden Eintrag im Feld «permissions» mit **Auth → OAuth 2.0 scopes** derselben App. Speichere die freigegebenen Scopes mit Leerzeichen, starte den Server neu und melde dich bei dieser Verbindung an. |
| Falsche Redirect-URL oder Timeout | Vergleiche Schema, Host, Port und Pfad in Portal und MCP zeichengetreu. Öffne den Login erneut und schliesse ihn im Browser auf demselben Rechner ab. |
| `Not enough permissions to access Native PKCE protocol` | Trage für reguläres OAuth das Client Secret und die registrierte Callback-URL der betreffenden App ein. [Native PKCE bei LinkedIn](https://learn.microsoft.com/en-us/linkedin/shared/authentication/authorization-code-flow-native) |
| `401` oder abgelaufener Token | Melde die betroffene Verbindung mit `login` erneut an. Der Server nutzt einen vorhandenen Refresh-Token, sofern LinkedIn einen ausgestellt hat. |
| `403 ACCESS_DENIED` trotz Login | Bei persönlichen Texten Produkt und Member-Scope prüfen. Bei persönlichen Kennzahlen mit dem Konto anmelden, das den Beitrag veröffentlicht hat. Bei Seiten zusätzlich die Rolle des angemeldeten Kontos auf genau dieser Seite prüfen. Vergleiche anschliessend `requested_scopes` und `scope`. |
| `429` bei der Auswertung | Prüfe das Kontingent der App im Developer Portal. Im Development Tier gelten 100 Aufrufe pro Mitglied und 500 pro App in 24 Stunden. Persönliche Post-Analytics brauchen einen Aufruf pro ausgewählter Kennzahl, zuzüglich Wiederholungen. [LinkedIn-Limits](https://learn.microsoft.com/en-us/linkedin/marketing/increasing-access) |

## Manuelle Konfiguration mit uvx

Beispiel für einen MCP-Client mit `uvx` im Suchpfad und **ausschliesslich Seitenanalyse**. Ersetze die beiden Platzhalter durch die Werte deiner Community-Management-App. Speichere das Secret in deiner lokalen MCP-Konfiguration. Der Aufruf `login {"connection":"analytics"}` erzeugt den Token.

```json
{
  "mcpServers": {
    "flin-linkedin-posts-mcp": {
      "command": "uvx",
      "args": ["--refresh", "--prerelease", "disallow", "flin-linkedin-posts-mcp@latest"],
      "env": {
        "LINKEDIN_ANALYTICS_CLIENT_ID": "<CLIENT_ID>",
        "LINKEDIN_ANALYTICS_CLIENT_SECRET": "<CLIENT_SECRET>",
        "LINKEDIN_ANALYTICS_REDIRECT_URI": "http://127.0.0.1:63142/callback",
        "LINKEDIN_ANALYTICS_SCOPES": "r_organization_social rw_organization_admin"
      }
    }
  }
}
```

Für Portability setzt du im selben `env`-Objekt `LINKEDIN_CLIENT_ID`, `LINKEDIN_CLIENT_SECRET`, `LINKEDIN_REDIRECT_URI` und `LINKEDIN_SCOPES` mit den Werten der Portability-Spalte. Beide Variablengruppen können nebeneinander stehen. [Beispiel für die Umgebungsvariablen](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/.env.example)

## Betrieb und weitere Dokumentation

- **Updates.** Der Desktop-Starter lädt bei jedem Serverstart die neueste stabile PyPI-Version. Starte einen laufenden Server neu, um ein Update zu übernehmen. Für neue Einstellungsfelder oder einen neuen Starter importierst du einmal das passende MCPB. `auth_status {}` zeigt die laufende Version unter `data.server_version`. [PyPI](https://pypi.org/project/flin-linkedin-posts-mcp/) · [Desktop-Anleitung](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/docs/claude-desktop-macos.md)
- **Token und Daten.** Die beiden Verbindungen speichern ihre Tokens standardmässig lokal unter `~/.flin-linkedin-posts-mcp/`. Tool-Ergebnisse gelangen an den MCP-Client und können bei einem Cloud-Client an dessen Anbieter übermittelt werden. `logout {"connection":"analytics"}` entfernt den lokalen Analytics-Token. Widerrufe die App-Freigabe bei Bedarf zusätzlich in deinen LinkedIn-Einstellungen. [Sicherheitsmodell](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/SECURITY.md) · [LinkedIn Developer AI Policy](https://learn.microsoft.com/en-us/linkedin/marketing/developer-ai-policy)
- **Tools und Kennzahlen.** Die Referenz erklärt Entwurfsabgleich, Datumsbereiche, Tageswerte, optionale Social-Metadata-Rechte und das Zusammenführen persönlicher Texte mit Kennzahlen. [Tool- und API-Referenz](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/docs/linkedin-analytics-access-application.md)
- **Entwicklung.** Im Checkout mit Python ab 3.11 und `uv` die Befehle `uv sync --locked --extra dev`, `uv run pytest -q` und `uv run ruff check .` ausführen. Der Einstiegspunkt ist `uv run flin-linkedin-posts-mcp`. [Release-Anleitung](https://github.com/flin-agency/flin-linkedin-posts-mcp/blob/main/docs/releasing.md) · [Dokumentationsarchiv](https://github.com/flin-agency/flin-linkedin-posts-mcp/tree/main/docs/archive)
