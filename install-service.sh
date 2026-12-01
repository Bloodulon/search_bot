#!/usr/bin/env bash
set -euo pipefail

PROJECT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
SERVICE_NAME="username-hunter"
SERVICE_FILE="/etc/systemd/system/${SERVICE_NAME}.service"
RUN_USER="$(id -un)"
RUN_GROUP="$(id -gn)"

cd "$PROJECT_DIR"

if [[ ! -f .env ]]; then
  echo "Missing $PROJECT_DIR/.env. Run ./install.sh first."
  exit 1
fi

if [[ ! -x .venv/bin/python ]]; then
  echo "Missing virtual environment. Run ./install.sh first."
  exit 1
fi

if ! find . -maxdepth 2 -name '*.session' -print -quit | grep -q .; then
  echo "Telegram session not found. First run: .venv/bin/python main.py"
  echo "Complete Telegram authorization, then run this script again."
  exit 1
fi

sudo tee "$SERVICE_FILE" >/dev/null <<EOF
[Unit]
Description=Telegram Username Hunter
After=network-online.target
Wants=network-online.target

[Service]
Type=simple
User=$RUN_USER
Group=$RUN_GROUP
WorkingDirectory=$PROJECT_DIR
EnvironmentFile=$PROJECT_DIR/.env
ExecStart=$PROJECT_DIR/.venv/bin/python $PROJECT_DIR/main.py
Restart=on-failure
RestartSec=5
TimeoutStopSec=30
PrivateTmp=true
NoNewPrivileges=true

[Install]
WantedBy=multi-user.target
EOF

sudo systemctl daemon-reload
sudo systemctl enable --now "$SERVICE_NAME"
sudo systemctl --no-pager --full status "$SERVICE_NAME"

echo
echo "Service installed. Logs: journalctl -u $SERVICE_NAME -f"
