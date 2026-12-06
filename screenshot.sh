#!/usr/bin/env bash
HERE="$(cd "$(dirname "$(readlink -f "$0")")" && pwd)"
cd "$HERE"
setsid "$HERE/.venv/bin/python" -m src "$@" </dev/null >>/tmp/screenshot.log 2>&1 &
exit 0
