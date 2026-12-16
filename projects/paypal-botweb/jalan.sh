#!/usr/bin/env bash
cd "$(dirname "$0")"
. .venv/bin/activate 2>/dev/null || true
exec python cli.py "$@"
