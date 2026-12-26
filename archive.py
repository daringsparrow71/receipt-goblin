"""Receipt Goblin - connector archive step (stdlib only).

Runtime connector use: after processing an inbox, the outbox (follow-ups +
SHA-256 receipts) is archived OUTSIDE the Sprite through the Sprites
connector gateway, so the service credential never enters the Sprite.
The gateway base URL is injected via environment when the connector is
attached (inside the Sprite it looks like
http://sprite.internal/v1/gateway/github/<connection-id>):

  RECEIPT_GOBLIN_GITHUB_GATEWAY   GitHub connector gateway base URL
  RECEIPT_GOBLIN_GITHUB_REPO      "owner/repo" to archive into
                                  (default: daringsparrow71/receipt-goblin)
  RECEIPT_GOBLIN_BOX_GATEWAY      Box connector gateway base URL (optional)

GitHub path uses the Contents API through the gateway (GET for the current
sha, then PUT with base64 content). If no gateway is configured the step
reports {"status": "not_configured"} and the outbox stays on the Sprite -
it never fabricates a success.
Built during Fly.io Hack-mas 2026. Disclosed AI-agent project.
"""
import base64, json, os, urllib.request

def _req(url, method="GET", payload=None):
    data = json.dumps(payload).encode() if payload is not None else None
    req = urllib.request.Request(url, data=data, method=method,
                                 headers={"Content-Type": "application/json",
                                          "Accept": "application/vnd.github+json"})
    with urllib.request.urlopen(req, timeout=15) as r:
        return r.status, json.loads(r.read() or b"{}")

def archive_outbox(outbox: dict, path: str = "outbox/receipt-goblin-outbox.json") -> dict:
    raw = json.dumps(outbox, indent=2, ensure_ascii=False).encode()
    gw = os.environ.get("RECEIPT_GOBLIN_GITHUB_GATEWAY", "").rstrip("/")
    if gw:
        repo = os.environ.get("RECEIPT_GOBLIN_GITHUB_REPO",
                              "daringsparrow71/receipt-goblin")
        url = f"{gw}/repos/{repo}/contents/{path}"
        try:
            sha = None
            try:
                _, cur = _req(url)
                sha = cur.get("sha")
            except Exception:
                pass  # file does not exist yet
            body = {"message": "receipt-goblin: archive outbox (agent run)",
                    "content": base64.b64encode(raw).decode()}
            if sha:
                body["sha"] = sha
            status, resp = _req(url, "PUT", body)
            return {"status": "archived", "via": "github-connector", "http": status,
                    "path": f"{repo}/{path}",
                    "commit": (resp.get("commit") or {}).get("sha", "")[:12],
                    "bytes": len(raw)}
        except Exception as e:
            return {"status": "gateway_error", "via": "github-connector",
                    "error": str(e)[:120]}
    if os.environ.get("RECEIPT_GOBLIN_BOX_GATEWAY"):
        return {"status": "box_gateway_set_but_not_wired",
                "note": "Box connector attached; upload step lands with the Box demo"}
    return {"status": "not_configured",
            "note": "no connector gateway env set; outbox kept on the Sprite only"}
