"""Resolve and verify Positron Open VSX extension VSIX URLs via P3M (Windows OS cert store)."""

import json
import ssl
import sys
import urllib.error
import urllib.request


GALLERY_URL = "https://p3m.dev/openvsx/latest/vscode/gallery/extensionquery"


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def resolve_vsix_url(extension_id: str, target_platform: str = "win32-x64") -> tuple[str, str]:
    ctx = ssl.create_default_context()
    payload = json.dumps(
        {
            "filters": [{"criteria": [{"filterType": 7, "value": extension_id}]}],
            "flags": 19,
        }
    ).encode("utf-8")
    req = urllib.request.Request(
        GALLERY_URL,
        data=payload,
        headers={
            "Content-Type": "application/json",
            "Accept": "application/json;api-version=3.0-preview.1",
            "User-Agent": "Positron/2026.11.1",
        },
        method="POST",
    )
    with urllib.request.urlopen(req, context=ctx, timeout=20) as resp:
        data = json.loads(resp.read().decode("utf-8"))

    extensions = data.get("results", [{}])[0].get("extensions", [])
    if not extensions:
        raise RuntimeError(f"Extension '{extension_id}' not found on P3M gallery.")

    versions = extensions[0].get("versions", [])
    match = next(
        (v for v in versions if v.get("targetPlatform") == target_platform),
        None,
    )
    if match is None and target_platform == "universal":
        match = next((v for v in versions if not v.get("targetPlatform")), None)
    if match is None:
        raise RuntimeError(
            f"No version of '{extension_id}' found for targetPlatform='{target_platform}'."
        )

    asset_url = next(
        (
            f["source"]
            for f in match.get("files", [])
            if f.get("assetType") == "Microsoft.VisualStudio.Services.VSIXPackage"
        ),
        None,
    )
    if not asset_url:
        raise RuntimeError(f"No VSIXPackage asset URL found for '{extension_id}' {match['version']}.")

    if target_platform and target_platform != "universal":
        asset_url = f"{asset_url}?targetPlatform={target_platform}"

    opener = urllib.request.build_opener(urllib.request.HTTPSHandler(context=ctx), _NoRedirect())
    try:
        with opener.open(
            urllib.request.Request(asset_url, headers={"User-Agent": "Positron/2026.11.1"}, method="HEAD"),
            timeout=20,
        ) as head_resp:
            return match["version"], head_resp.url
    except urllib.error.HTTPError as err:
        if err.code in (301, 302, 303, 307, 308) and err.headers.get("Location"):
            return match["version"], err.headers["Location"]
        raise


if __name__ == "__main__":
    ext_id = sys.argv[1] if len(sys.argv) > 1 else "openai.chatgpt"
    platform = sys.argv[2] if len(sys.argv) > 2 else "win32-x64"
    version, url = resolve_vsix_url(ext_id, platform)
    print(json.dumps({"extension": ext_id, "version": version, "url": url}))
