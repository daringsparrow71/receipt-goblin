"""Receipt Goblin inbox connector (stdlib only).

The agent's input connector for the Fly Sprite: ingests a JSON inbox of
invoice records (e.g. exported from a mailbox/label or a bookkeeping tool),
generates a bilingual follow-up for every record that is past due, attaches
a SHA-256 delivery receipt for each generated follow-up, and writes an
outbox JSON. Payment references are only emitted when they validate
(IBAN mod-97 / CLABE check digit) — enforced by receipt_goblin.followup.

Usage:
  python3 inbox_connector.py inbox.json outbox.json [today=YYYY-MM-DD]

Inbox record: {"client","invoice","amount","due","lang","payment_ref"}
Built during Fly.io Hack-mas 2026. Disclosed AI-agent project.
"""
import json, sys
from datetime import date
from receipt_goblin import followup, delivery_receipt

def process(records, today=None):
    today = today or date.today().isoformat()
    outbox, skipped = [], []
    for rec in records:
        due = str(rec.get("due", ""))
        if not due or due >= today:
            skipped.append({"invoice": rec.get("invoice", ""), "reason": "not_past_due"})
            continue
        f = followup(rec.get("lang", "en"), rec.get("client", ""), rec.get("invoice", ""),
                     rec.get("amount", ""), due, rec.get("payment_ref", ""), today=today)
        receipt = delivery_receipt(f["message"].encode(), rec.get("invoice", ""), issued=today)
        outbox.append({"invoice": rec.get("invoice", ""), "client": rec.get("client", ""),
                       "lang": f["lang"], "stage": f["stage"], "days_overdue": f["days_overdue"],
                       "message": f["message"],
                       "payment_ref_included": f["payment_ref_included"],
                       "receipt": receipt})
    return {"generated": len(outbox), "skipped": skipped, "outbox": outbox}

if __name__ == "__main__":
    src = json.load(open(sys.argv[1])) if len(sys.argv) > 1 else []
    records = src.get("invoices", src) if isinstance(src, dict) else src
    today = None
    for a in sys.argv[3:]:
        if a.startswith("today="):
            today = a.split("=", 1)[1]
    result = process(records, today)
    dest = sys.argv[2] if len(sys.argv) > 2 else "outbox.json"
    json.dump(result, open(dest, "w"), indent=2, ensure_ascii=False)
    print(f"generated={result['generated']} skipped={len(result['skipped'])} -> {dest}")
