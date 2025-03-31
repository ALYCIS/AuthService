#!/bin/sh

if [ -f /run/secrets/private_key.pem ]; then
    export PRIVATE_KEY_PATH="/run/secrets/private_key.pem"
    export PUBLIC_KEY_PATH="/app/secrets/public_key.pem"
    echo "SECRET_KEY has been set from secrets file"
else
    echo "Error: /run/secrets/private_key.pem file not found"
    exit 1
fi
echo "volume mounted: $(ls -la /data/excel_files)"
echo "Starting the application..."
exec uv run __main__.py