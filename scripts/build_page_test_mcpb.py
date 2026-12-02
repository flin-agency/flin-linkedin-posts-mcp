"""Create a separate Claude extension that runs this Mac's development checkout."""
from __future__ import annotations

import json
import os
from pathlib import Path
import zipfile


ROOT = Path(__file__).resolve().parents[1]


def build_page_test_bundle(root: Path = ROOT) -> Path:
    server = root / ".venv/bin/flin-linkedin-posts-mcp"
    if not os.access(server, os.X_OK):
        raise ValueError("Run uv sync --locked in the checkout before building the local test extension.")

    manifest = json.loads((root / "manifest.json").read_text())
    manifest.update({
        "name": "flin-linkedin-page-test",
        "display_name": "flin LinkedIn – Seitentest (lokal)",
        "description": "Liest die Unternehmensseite über die lokale Entwicklungsversion auf diesem Mac.",
    })
    manifest.pop("documentation")
    fields = manifest["user_config"]
    manifest["user_config"] = {name: fields[name] for name in (
        "analytics_client_id", "analytics_client_secret", "analytics_redirect_uri",
    )}
    fields["analytics_client_id"].update(required=True, description="Client ID der Community-Management-App.")
    fields["analytics_client_secret"]["description"] = "Client Secret dieser App für den regulären OAuth-Login."
    fields["analytics_redirect_uri"].update(required=True, default="http://127.0.0.1:63142/callback",
                                           description="Callback-URL aus dem Auth-Tab der Community-Management-App.")
    manifest["server"]["mcp_config"]["env"] = {
        "LINKEDIN_ANALYTICS_CLIENT_ID": "${user_config.analytics_client_id}",
        "LINKEDIN_ANALYTICS_CLIENT_SECRET": "${user_config.analytics_client_secret}",
        "LINKEDIN_ANALYTICS_REDIRECT_URI": "${user_config.analytics_redirect_uri}",
        "LINKEDIN_ANALYTICS_SCOPES": "r_organization_social rw_organization_admin",
    }
    launcher = f"""import os
from pathlib import Path

directory = Path.home() / ".flin-linkedin-posts-mcp" / "page-test"
os.environ["LINKEDIN_TOKEN_FILE"] = str(directory / "tokens.json")
os.environ["LINKEDIN_ANALYTICS_TOKEN_FILE"] = str(directory / "tokens.analytics.json")
executable = {str(server)!r}
os.execv(executable, [executable])
"""
    output = root / "dist" / "local-test" / "flin-linkedin-seitentest.mcpb"
    output.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(output, "w", compression=zipfile.ZIP_DEFLATED) as archive:
        archive.writestr("manifest.json", json.dumps(manifest, indent=2, ensure_ascii=False))
        archive.writestr("desktop/server.py", launcher)
        archive.writestr("pyproject.toml", '[project]\nname="flin-page-test-launcher"\nversion="0.0.0"\nrequires-python=">=3.11"\n')
        archive.write(root / "LICENSE", "LICENSE")
    return output


if __name__ == "__main__":
    print(build_page_test_bundle())
