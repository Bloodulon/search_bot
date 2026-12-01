#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$PROJECT_DIR"

if ! command -v python3 >/dev/null 2>&1; then
  echo "Python 3 not found. Installing required Ubuntu packages..."
  sudo apt-get update
  sudo apt-get install -y python3 python3-venv python3-pip
fi

if ! python3 -m venv --help >/dev/null 2>&1; then
  sudo apt-get update
  sudo apt-get install -y python3-venv
fi

python3 -m venv .venv
.venv/bin/python -m pip install --upgrade pip
.venv/bin/python -m pip install -r requirements.txt

mkdir -p data sessions

if [[ ! -f .env ]]; then
  cp .env.example .env
  chmod 600 .env
  echo
  echo "Created $PROJECT_DIR/.env"
  echo "Fill it before starting the bot: nano .env"
else
  chmod 600 .env
  echo "Existing .env preserved."
fi

echo
echo "Installation complete."
echo "Next steps:"
echo "  1. nano .env"
echo "  2. .venv/bin/python authorize.py --qr   # first Telegram authorization"
echo "  3. ./install-service.sh"
