#!/usr/bin/env bash
# One-time setup: creates .venv and installs the pinned libraries.
set -euo pipefail
cd "$(dirname "$0")"

python3 -c 'import sys; sys.exit(not (3, 10) <= sys.version_info[:2] <= (3, 12))' \
    || { echo "Python 3.10, 3.11 veya 3.12 gerekli. Mevcut: $(python3 --version)"; exit 1; }
python3 -m venv .venv \
    || { echo "venv olusturulamadi. Kur: sudo apt install python3-venv"; exit 1; }
.venv/bin/pip install --upgrade pip
.venv/bin/pip install -r requirements.txt
echo "Kurulum tamam. Ortami ac: source .venv/bin/activate"
