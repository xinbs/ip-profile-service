#!/bin/bash
set -e

echo ">>> Starting IP Profile Service..."
echo ">>> Data directory: ${DATA_DIR:-/app/data}"

# Ensure log directory exists
mkdir -p /app/logs

# Initial data check
# We check for the files that are expected for the "City" (2) choice.
if [ ! -f "${DATA_DIR:-/app/data}/dbip-city-ipv4.csv" ] || [ ! -f "${DATA_DIR:-/app/data}/geolite2-asn-ipv4.csv" ]; then
  echo ">>> Data files not found, running update script..."
  
  # Use env vars for non-interactive mode
  # 3 = All Data (Country + City), n = No IPv6
  export DATA_CHOICE=3
  export DOWNLOAD_IPV6=n
  
  cd /app && ./update_data_fixed.sh
fi

# Start auto-update daemon in background
if [ -f "/app/auto_update_daemon.sh" ]; then
    echo ">>> Starting auto-update daemon..."
    # Run in background, redirect logs
    nohup /app/auto_update_daemon.sh > /app/logs/auto_update.log 2>&1 &
else
    echo ">>> WARNING: auto_update_daemon.sh not found!"
fi

echo ">>> Starting web server..."
# Use exec to replace shell with uvicorn process
exec uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-3080} --workers 2
