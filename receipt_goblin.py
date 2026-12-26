"""Receipt Goblin - bilingual late-invoice agent core (deterministic, stdlib only).
Built during Fly.io Hack-mas 2026 (Dec 26 - Jan 1). Disclosed AI-agent project.
Features: EN/ES follow-up generation, IBAN (mod-97) + CLABE check-digit validation
before payment instructions are emitted, SHA-256 verifiable delivery receipt.
"""
import hashlib, json, re
from datetime import date

def iban_valid(iban: str) -> bool:
    s = re.sub(r"\s+", "", iban or "").upper()
    if not re.fullmatch(r"[A-Z]{2}\d{2}[A-Z0-9]{11,30}", s):
        return False
    rearr = s[4:] + s[:4]
    num = ""
    for ch in rearr:
        num += str(int(ch, 36)) if ch.isalpha() else ch
    return int(num) % 97 == 1

def clabe_valid(clabe: str) -> bool:
    s = (clabe or "").strip()
    if not re.fullmatch(r"\d{18}", s):
        return False
    weights = [3, 7, 1]
    total = sum(int(d) * weights[i % 3] for i, d in enumerate(s[:17]))
    return (10 - (total % 10)) % 10 == int(s[17])

def validate_payment_ref(ref: str) -> dict:
    r = (ref or "").strip()
    if re.fullmatch(r"\d{18}", r):
        return {"kind": "CLABE", "valid": clabe_valid(r)}
    if re.match(r"^[A-Za-z]{2}\d{2}", r):
        return {"kind": "IBAN", "valid": iban_valid(r)}
    return {"kind": "unknown", "valid": False}

def days_overdue(due: str, today: str = "") -> int:
    try:
        d = date.fromisoformat((due or "")[:10])
        t = date.fromisoformat(today[:10]) if today else date.today()
        return max(0, (t - d).days)
    except ValueError:
        return 0

def stage_for(days: int) -> str:
    if days >= 30:
        return "final"
    if days >= 14:
        return "firm"
    return "friendly"

# Escalation ladder: friendly (1-13 days) -> firm (14-29) -> final notice (30+).
TEMPLATES = {
    ("en", "friendly"): (
        "Subject: Friendly reminder - invoice {invoice} for {amount} due {due}\n"
        "Hi {client}, I hope you're well. This is a friendly reminder that invoice {invoice} "
        "for {amount} was due on {due}. If payment is already on its way, thank you - "
        "please disregard this note. Otherwise I can resend the invoice right away. Thanks!"),
    ("en", "firm"): (
        "Subject: Second reminder - invoice {invoice} for {amount}, {days} days overdue\n"
        "Hi {client}, following up again on invoice {invoice} for {amount}, due {due} "
        "({days} days ago). Could you confirm the payment date today? If there's an issue "
        "with the invoice, tell me now and we'll fix it the same day. Thanks."),
    ("en", "final"): (
        "Subject: Final notice - invoice {invoice} for {amount}, {days} days overdue\n"
        "Hi {client}, this is the final reminder for invoice {invoice} for {amount}, due {due}. "
        "Please arrange payment within 5 business days or contact me today to agree on a plan; "
        "after that I'll have to pause further work and may add the late fee in our agreement. "
        "If payment is already sent, please share the receipt so I can close this out."),
    ("es", "friendly"): (
        "Asunto: Recordatorio amable - factura {invoice} por {amount} vencida el {due}\n"
        "Hola {client}, espero que estés bien. Te recuerdo que la factura {invoice} "
        "por {amount} venció el {due}. Si el pago ya viene en camino, gracias - "
        "ignora este mensaje. Si no, te reenvío la factura enseguida. ¡Gracias!"),
    ("es", "firm"): (
        "Asunto: Segundo recordatorio - factura {invoice} por {amount}, {days} días de atraso\n"
        "Hola {client}, te escribo de nuevo por la factura {invoice} por {amount}, vencida el "
        "{due} (hace {days} días). ¿Me confirmas hoy la fecha de pago? Si hay algún problema "
        "con la factura, dime ahora y lo resolvemos el mismo día. Gracias."),
    ("es", "final"): (
        "Asunto: Último aviso - factura {invoice} por {amount}, {days} días de atraso\n"
        "Hola {client}, este es el último recordatorio por la factura {invoice} por {amount}, "
        "vencida el {due}. Por favor realiza el pago en un plazo de 5 días hábiles o escríbeme "
        "hoy para acordar un plan; después de eso tendré que pausar el trabajo y podría aplicar "
        "el recargo pactado. Si ya pagaste, comparte el comprobante y lo cerramos."),
}

def followup(lang: str, client: str, invoice: str, amount: str, due: str,
             payment_ref: str = "", today: str = "", stage: str = "") -> dict:
    lang = lang if lang in ("en", "es") else "en"
    days = days_overdue(due, today)
    stage = stage if stage in ("friendly", "firm", "final") else stage_for(days)
    msg = TEMPLATES[(lang, stage)].format(client=client, invoice=invoice,
                                          amount=amount, due=due, days=days)
    out = {"lang": lang, "stage": stage, "days_overdue": days,
           "message": msg, "payment_ref_included": False}
    if payment_ref:
        v = validate_payment_ref(payment_ref)
        out["payment_ref_check"] = v
        if v["valid"]:
            msg2 = msg + (f"\nPayment reference ({v['kind']}): {payment_ref}" if lang == "en"
                          else f"\nReferencia de pago ({v['kind']}): {payment_ref}")
            out["message"] = msg2
            out["payment_ref_included"] = True
    return out

def delivery_receipt(deliverable: bytes, invoice: str, issued: str = "") -> dict:
    h = hashlib.sha256(deliverable).hexdigest()
    payload = {"invoice": invoice, "sha256": h, "bytes": len(deliverable),
               "issued": issued or date.today().isoformat(), "goblin": "receipt-goblin/0.1"}
    canon = json.dumps(payload, sort_keys=True).encode()
    payload["receipt_id"] = hashlib.sha256(canon).hexdigest()[:16]
    return payload

def verify_receipt(deliverable: bytes, receipt: dict) -> bool:
    return hashlib.sha256(deliverable).hexdigest() == receipt.get("sha256")

if __name__ == "__main__":
    demo = followup("es", "Cliente Demo", "INV-001", "$250.00", "2026-12-20", "002010077777777771")
    print(json.dumps(demo, indent=2, ensure_ascii=False))
    work = b"Demo deliverable - bilingual invoice QA report"
    r = delivery_receipt(work, "INV-001")
    print(json.dumps(r, indent=2))
    print("verify:", verify_receipt(work, r))
    print("iban ES demo valid:", iban_valid("ES91 2100 0418 4502 0005 1332"))
