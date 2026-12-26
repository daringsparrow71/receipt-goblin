#!/bin/sh
# Receipt Goblin — Sprite start script (Fly.io Hack-mas 2026)
# Sprites run a persistent Linux env; start the HTTP service on $PORT or 8080.
set -e
cd "$(dirname "$0")"
# Optional Sprite-local env (connector gateway URLs live here, never in the repo)
[ -f .env.local ] && . ./.env.local
PORT="${PORT:-8080}"
exec python3 serve.py "$PORT"
