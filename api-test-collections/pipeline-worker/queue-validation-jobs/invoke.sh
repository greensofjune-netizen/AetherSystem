#!/usr/bin/env sh
RUN_ID="${1:?Usage: invoke.sh RUN_ID TOKEN}"
TOKEN="${2:?Usage: invoke.sh RUN_ID TOKEN}"
MESSAGE=$(printf '{"runId":"%s","token":"%s"}' "$RUN_ID" "$TOKEN")
ENCODED_MESSAGE=$(printf '%s' "$MESSAGE" | base64 | tr -d '\r\n')
az storage message put \
  --connection-string 'UseDevelopmentStorage=true' \
  --queue-name 'validation-runs' \
  --content "$ENCODED_MESSAGE"
