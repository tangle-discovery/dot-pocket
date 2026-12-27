#!/bin/sh
# Run from any directory. Explicit --zip and --save paths are caller-relative.
set -eu
app=$(CDPATH='' cd "$(dirname "$0")" && pwd)
py=python3
if ! "$py" -c 'from PIL import Image' 2>/dev/null; then
    python3 -m venv "$app/.score-venv"
    py="$app/.score-venv/bin/python"
    "$py" -m pip install --disable-pip-version-check -q Pillow==12.3.0 >&2
fi
sh "$app/core/build.sh" probe
"$py" -B "$app/scorer/score.py" "$@"
