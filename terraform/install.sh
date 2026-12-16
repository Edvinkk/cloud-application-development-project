#!/bin/bash

set -euo pipefail

base=/opt/vehicle-tracker
database=/var/lib/vehicle-tracker/vehicles.db

# Wait for the initial server configuration to finish
cloud-init status --wait
test -f "$base/server-ready"

# Prevent multiple deployments from running at the same time
exec 9>/run/vehicle-tracker-deploy.lock
flock -w 120 9

# Create a separate directory for the new application version
release=$(mktemp -d "$base/releases/release.XXXXXXXX")
chmod 755 "$release"

# Download the application from S3
"$base/tools/bin/aws" s3 cp "$1" "$release/app.tar.gz" \
    --region us-east-1 --only-show-errors

# Check that the downloaded files match the original build
echo "$2  $release/app.tar.gz" | sha256sum --check

# Extract the application files
tar -xzf "$release/app.tar.gz" -C "$release" --no-same-owner

# Create a virtual environment and install Python dependencies
python3 -m venv "$release/venv"

"$release/venv/bin/pip" install --quiet -r "$release/requirements.txt"

# Connect the application to the existing SQLite database
runuser -u vehicleapp -- touch "$database"
ln -s "$database" "$release/backend/vehicles.db"

# Store the deployed Git commit for verification
echo "$3" > "$release/frontend/dist/release.txt"

# Keep track of the previous working version
previous=$(readlink "$base/current" || true)

activate() {
    ln -sfn "$1" "$base/next"
    mv -Tf "$base/next" "$base/current"
    systemctl restart vehicle-tracker
}

# Restore the previous version if deployment fails
rollback() {
    trap - ERR

    journalctl -u vehicle-tracker -n 25 --no-pager

    if [[ -n "$previous" ]]; then
        activate "$previous"
    else
        systemctl stop vehicle-tracker
        unlink "$base/current"
    fi

    exit 1
}

systemctl enable vehicle-tracker

trap rollback ERR

# Switch to the new application version
activate "$release"

# Check that the backend and frontend are responding
curl -fsS --retry 15 --retry-all-errors --retry-delay 2 \
    http://127.0.0.1/api/vehicles -o /dev/null

curl -fsS http://127.0.0.1/ | grep -q 'id="root"'

trap - ERR

# Keep the current and previous versions to save disk space
for directory in "$base"/releases/release.*; do
    if [[ "$directory" != "$release" && "$directory" != "$previous" ]]; then
        rm -rf -- "$directory"
    fi
done