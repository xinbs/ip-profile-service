#!/bin/bash
# scripts/auto_update_daemon.sh

echo ">>> Starting Auto-Update Daemon..."
echo ">>> Will update data every 24 hours."

# Ensure executable permissions for the update script
chmod +x /app/update_data_fixed.sh

while true; do
    # Wait 24 hours (86400 seconds)
    echo ">>> Next update in 24 hours..."
    sleep 86400

    echo ">>> [$(date)] Starting scheduled data update..."

    # Set defaults if not set (Default to All data and No IPv6)
    export DATA_CHOICE=${DATA_CHOICE:-3}
    export DOWNLOAD_IPV6=${DOWNLOAD_IPV6:-n}
    
    # Run update script
    # We run it from /app because the script might use relative paths or expect to be in project root
    # But the script uses `dirname $0` or relative paths?
    # Let's check update_data_fixed.sh again. It uses `DATA_DIR="./data"`.
    # So we should cd to /app before running it.
    
    (cd /app && ./update_data_fixed.sh)

    if [ $? -eq 0 ]; then
        echo ">>> Update successful. Reloading service..."
        # Reload service
        # Try localhost with configured port
        PORT=${PORT:-3080}
        response=$(curl -s -m 10 "http://localhost:$PORT/admin/reload")
        echo ">>> Reload response: $response"
    else
        echo ">>> Update failed. Retrying tomorrow."
    fi
done
