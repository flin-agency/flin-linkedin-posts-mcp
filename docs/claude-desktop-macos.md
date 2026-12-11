# Installation in Claude Desktop auf macOS

## Erweiterung installieren

1. Lade die Datei `flin-linkedin-posts-mcp-0.4.1-macos.mcpb` aus dem [Release für Version 0.4.1](https://github.com/flin-agency/flin-linkedin-posts-mcp/releases/tag/v0.4.1) herunter.
2. Öffne die Datei mit Claude Desktop oder wähle **Einstellungen → Erweiterungen → Erweiterte Einstellungen → Erweiterung installieren…**. Claude benötigt eine Version mit MCPB-0.4- und UV-Unterstützung. Beim ersten Start richtet Claude die Python-Laufzeit ein.
3. Trage die Client ID, das Client Secret, die Callback-URL und die freigegebenen Scopes bei der passenden App ein. Client Secrets gehören in die als sensibel markierten Felder der Erweiterung. Das Desktop-Formular verlangt die Client ID der Portability-App. Für eine reine Analytics-Installation steht die manuelle Konfiguration in der README. [API-Freigaben und Feldwerte](../README.md#2-mit-dem-mcp-verbinden) · [Manuelle Konfiguration mit uvx](../README.md#manuelle-konfiguration-mit-uvx)
4. Speichere die Einstellungen und starte den Server neu. Rufe für persönliche Beitragstexte `login {"connection":"portability"}` auf und prüfe den Zugriff mit `list_member_posts {"limit":1}`. Für Kennzahlen oder Unternehmensseiten verwendest du `login {"connection":"analytics"}`. Der Browser muss die Weiterleitung an denselben Rechner zurückgeben.

## LinkedIn-Unternehmensseite auswerten

1. Trage unter **Analytics app: permissions** für die Unternehmensseite `r_organization_social rw_organization_admin` ein. Wenn du mit der App auch persönliche Post-Kennzahlen abrufst, lautet der vollständige Wert `r_member_postAnalytics r_organization_social rw_organization_admin`. Für freigegebene persönliche Followerzahlen ergänze `r_member_profileAnalytics`.
2. Starte den Server nach dem Speichern neu. Rufe `login {"connection":"analytics"}` auf und bestätige die Berechtigungen mit dem Konto, das die Seite administriert.
3. Kopiere die URL deiner Unternehmensseite. Frage Claude «Zeige mir für diese LinkedIn-Seite die drei neuesten organischen Beiträge mit Datum, Impressionen, Klicks und Kommentaren» und füge die URL hinzu. Überprüfe den Seitennamen und die zurückgegebenen Post-IDs. [Einzelne Tool-Aufrufe und erwartete Ergebnisse](../README.md#3-zugriff-mit-einem-datenabruf-prüfen)

## Updates und Prüfsumme

Zum Release gehört `SHA256SUMS`. Lege beide Downloads in denselben Ordner und führe dort `shasum -a 256 -c SHA256SUMS` aus. Das MCPB wird ohne Herausgebersignatur verteilt.

Ab Installer 0.3.2 sind der automatische PyPI-Starter und die Felder für beide Verbindungen vorhanden. Bei einer älteren Installation importiere das aktuelle MCPB einmal. Danach lädt der Starter bei jedem Serverstart die neueste stabile PyPI-Version. Dafür braucht er Internetzugriff. Eine laufende Sitzung erhält das Update nach einem Neustart. `auth_status {}` zeigt die laufende Version unter `data.server_version`. Die Versionsnummer in der Erweiterungsliste bezieht sich auf den importierten Installer.

Für Änderungen an Eingabefeldern oder am Starter ist ein einmaliger Import des neuen MCPB erforderlich. Änderungen an den Werten bestehender Felder übernimmt der Server beim Neustart. Neue Berechtigungen erteilst du zusätzlich beim nächsten Login. [MCPB-Format](https://github.com/modelcontextprotocol/mcpb/blob/main/MANIFEST.md) · [Claude Desktop Hilfe](https://support.claude.com/en/articles/10949351-getting-started-with-local-mcp-servers-on-claude-desktop)

## Abmelden und Zugriff widerrufen

`logout {"connection":"portability"}` oder `logout {"connection":"analytics"}` entfernt den jeweiligen lokalen Token. Bei getrennten Apps bleiben die Zugangsdaten der anderen Verbindung erhalten. Den Zugriff bei LinkedIn widerrufst du im LinkedIn-Konto bei den verbundenen Diensten. Die Ergebnisse früherer Abfragen können weiterhin im Chatverlauf des verwendeten Clients stehen. [Sicherheitsmodell](../SECURITY.md)
