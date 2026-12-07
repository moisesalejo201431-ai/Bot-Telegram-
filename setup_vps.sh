#!/usr/bin/env bash
set -euo pipefail

mkdir -p /opt/themoy_cpm1_bot
cd /opt/themoy_cpm1_bot

python3 -m pip install --upgrade pip
python3 -m pip install -r requirements.txt

cat <<'EOF' > /etc/systemd/system/themoy-cpm1-bot.service
[Unit]
Description=THEMOY ELMAGODEV CPM1 Telegram Bot (VPS 162.35.168.35)
After=network.target

[Service]
Type=simple
WorkingDirectory=/opt/themoy_cpm1_bot
Environment="VPS_HOST=162.35.168.35"
Environment="VPS_HOSTNAME=vps3913795"
Environment="BOT_TOKEN=9094037585:AAFn7uRiu3VJ6HKn12wCLEX2evQwt6K7oL8"
Environment="ADMIN_ID=7922103965"
ExecStart=/usr/bin/python3 /opt/themoy_cpm1_bot/bot.py
Restart=always
RestartSec=5

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload
systemctl enable themoy-cpm1-bot.service
systemctl restart themoy-cpm1-bot.service
systemctl status themoy-cpm1-bot.service --no-pager
