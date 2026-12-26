"""Receipt Goblin HTTP service (stdlib only) - Sprite-ready wrapper.

Endpoints:
  GET  /health            -> {"ok": true}
  POST /followup          JSON {lang, client, invoice, amount, due, payment_ref}
                          -> followup dict (payment ref only included if it validates)
  POST /receipt           JSON {deliverable_text, invoice}
                          -> SHA-256 delivery receipt
  POST /verify            JSON {deliverable_text, receipt}
                          -> {"valid": bool}
Run: python3 serve.py [port]   (default 8080)
Built during Fly.io Hack-mas 2026. Disclosed AI-agent project.
"""
import json, os, sys
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from receipt_goblin import followup, delivery_receipt, verify_receipt
from inbox_connector import process
from archive import archive_outbox

HERE = os.path.dirname(os.path.abspath(__file__))

class Handler(BaseHTTPRequestHandler):
    def _json(self, code, obj):
        body = json.dumps(obj).encode()
        self.send_response(code)
        self.send_header("Content-Type", "application/json")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        if self.path == "/health":
            self._json(200, {"ok": True, "service": "receipt-goblin"})
        elif self.path in ("/", "/index.html"):
            try:
                body = open(os.path.join(HERE, "ui.html"), "rb").read()
                self.send_response(200)
                self.send_header("Content-Type", "text/html; charset=utf-8")
                self.send_header("Content-Length", str(len(body)))
                self.end_headers()
                self.wfile.write(body)
            except OSError:
                self._json(404, {"error": "no_ui"})
        else:
            self._json(404, {"error": "not_found"})

    def do_POST(self):
        try:
            n = int(self.headers.get("Content-Length") or 0)
            data = json.loads(self.rfile.read(n) or b"{}")
        except Exception:
            return self._json(400, {"error": "bad_json"})
        if self.path == "/followup":
            out = followup(data.get("lang", "en"), data.get("client", ""), data.get("invoice", ""),
                           data.get("amount", ""), data.get("due", ""), data.get("payment_ref", ""))
            return self._json(200, out)
        if self.path == "/receipt":
            r = delivery_receipt(str(data.get("deliverable_text", "")).encode(),
                                 data.get("invoice", ""))
            return self._json(200, r)
        if self.path == "/verify":
            ok = verify_receipt(str(data.get("deliverable_text", "")).encode(),
                                data.get("receipt") or {})
            return self._json(200, {"valid": bool(ok)})
        if self.path == "/run":
            src = data.get("invoices")
            if src is None:
                demo = os.path.join(HERE, "demo_inbox.json")
                src = json.load(open(demo)) if os.path.exists(demo) else []
                src = src.get("invoices", src) if isinstance(src, dict) else src
            result = process(src, data.get("today") or None)
            result["archive"] = archive_outbox(result)
            return self._json(200, result)
        return self._json(404, {"error": "not_found"})

    def log_message(self, *a):
        pass

if __name__ == "__main__":
    port = int(sys.argv[1]) if len(sys.argv) > 1 else 8080
    ThreadingHTTPServer(("0.0.0.0", port), Handler).serve_forever()
