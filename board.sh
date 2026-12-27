#!/bin/sh
set -eu
cd "$(dirname "$0")"
py=python3
if ! "$py" -c 'from PIL import Image' 2>/dev/null; then
    python3 -m venv .score-venv
    py=.score-venv/bin/python
    "$py" -m pip install --disable-pip-version-check -q Pillow==12.3.0 >&2
fi
sh core/build.sh probe
"$py" -B scorer/shoot.py "$@"
