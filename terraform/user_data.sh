#!/bin/bash

set -euo pipefail

export DEBIAN_FRONTEND=noninteractive

# Install the packages required to run the application
apt-get update
apt-get install -y python3-venv nginx curl snapd

# Create a separate user to run the backend
if ! id vehicleapp >/dev/null 2>&1; then
    useradd --system --create-home --shell /usr/sbin/nologin vehicleapp
fi

# Keep the database separate from application deployments
install -d -m 750 -o vehicleapp -g vehicleapp /var/lib/vehicle-tracker
install -d -m 755 /opt/vehicle-tracker/releases

# Install AWS CLI to download application files from S3
python3 -m venv /opt/vehicle-tracker/tools
/opt/vehicle-tracker/tools/bin/pip install --quiet awscli

# Configure FastAPI to run as a background service
cat > /etc/systemd/system/vehicle-tracker.service <<'EOF'
[Unit]
Description=Vehicle Maintenance and Expense Tracker
After=network.target

[Service]
User=vehicleapp
Group=vehicleapp
WorkingDirectory=/opt/vehicle-tracker/current/backend
ExecStart=/opt/vehicle-tracker/current/venv/bin/uvicorn main:app --host 127.0.0.1 --port 8000
Restart=on-failure
RestartSec=3
NoNewPrivileges=true
PrivateTmp=true

[Install]
WantedBy=multi-user.target
EOF

systemctl daemon-reload

# Configure Nginx to serve React and forward API requests to FastAPI
cat > /etc/nginx/sites-available/default <<'EOF'
server {
    listen 80 default_server;
    server_name _;

    root /opt/vehicle-tracker/current/frontend/dist;
    index index.html;

    location / {
        try_files $uri $uri/ /index.html;
    }

    location /api/ {
        proxy_pass http://127.0.0.1:8000;
        proxy_set_header Host $host;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    location = /docs {
        proxy_pass http://127.0.0.1:8000;
    }

    location = /openapi.json {
        proxy_pass http://127.0.0.1:8000;
    }
}
EOF

# Check the Nginx configuration before restarting
nginx -t
systemctl enable nginx
systemctl restart nginx

# Enable AWS Systems Manager for remote deployments
if ! snap list amazon-ssm-agent >/dev/null 2>&1; then
    snap install amazon-ssm-agent --classic
fi

snap start --enable amazon-ssm-agent

# Indicate that the initial server setup has finished
touch /opt/vehicle-tracker/server-ready