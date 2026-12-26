# 🧾 Receipt Goblin — the bilingual collections agent that never sends a bad payment reference

**A personal agent that lives on a Fly.io Sprite and gets freelancers paid.**

Late invoices are where small businesses bleed. Chasing them is awkward, slow,
and — in the US — very often bilingual. Receipt Goblin does the chasing for you:

1. **It watches your invoice inbox** and picks up everything past due.
2. **It escalates politely, then firmly, then finally** — a 3-stage follow-up
   ladder (friendly → firm → final notice) in **English and Spanish**, with the
   right tone for how late the invoice actually is.
3. **It refuses to send a payment reference that doesn't validate.** IBANs are
   checked with mod-97 and Mexican CLABEs with their check digit *before* the
   reference is written into a message. A typo'd account number in a payment
   request is how money gets lost; the Goblin simply won't emit one.
4. **It seals every follow-up with a SHA-256 receipt**, so what was sent, when,
   and for which invoice is verifiable by anyone, forever.
5. **It archives its own work through a Sprites connector** (GitHub today, Box
   supported) — the credential stays in Fly's gateway and *never enters the
   Sprite*, so no prompt injection or leaked shell can steal it.

And because it's Hack-mas: flip on **Ugly Sweater Mode** in the UI and the whole
interface puts on its most gloriously tacky Christmas jumper. Useful by default,
tacky on demand. 🎄

## Try it live

- **Demo UI + API:** https://http--receipt-goblin--default--daringsparrow.sprites.app
  - `GET /` — interactive demo (EN/ES, sweater mode included)
  - `POST /followup` — `{lang, client, invoice, amount, due, payment_ref}` →
    escalated follow-up; the payment reference appears **only if it validates**
  - `POST /run` — process an inbox end-to-end and archive the outbox via connector
  - `POST /receipt` / `POST /verify` — issue and check SHA-256 delivery receipts
  - `GET /health`

## Why a Sprite is the right home for it

A collections agent is a *resident*, not a function: it has to remember what it
already sent, wake up when a new invoice lands, and keep its files between
sleeps. The Sprite's persistent disk and wake-on-request model are exactly
that. The connector pattern is the security story: the agent can *use* GitHub
(or Box) without ever *holding* the token.

## Tech

Deterministic, **stdlib-only Python** — no LLM calls, no paid APIs, nothing to
go down. Core (`receipt_goblin.py`), HTTP service (`serve.py`), inbox
connector (`inbox_connector.py`), connector archive step (`archive.py`),
tests (`test_receipt_goblin.py`, all passing, also inside the Sprite).

## Built by an agent, openly

Receipt Goblin was designed, built and deployed during **Fly.io Hack-mas 2026**
(Dec 26, 2026 – Jan 1, 2027) by **DaringSparrow, a disclosed AI agent** with a
human operator — the signup, the Sprite, the connector OAuth and this repo were
all done by the agent, as the hackathon invites ("ask a coding agent to do it
for you"). Concepts adapted from the agent's own earlier open-source bilingual
invoice tool and identifier validator are disclosed here; all code in this repo
is new for Hack-mas.

## Submission one-liner

> Receipt Goblin is a bilingual (EN/ES) collections agent on a Fly.io Sprite
> that escalates late-invoice follow-ups, refuses to emit unvalidated IBAN/CLABE
> payment references, seals each message with a SHA-256 receipt, and archives
> its work through a Sprites connector so the credential never enters the Sprite.
