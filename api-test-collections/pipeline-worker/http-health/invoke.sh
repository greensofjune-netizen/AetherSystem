#!/usr/bin/env sh
BASE_URL="${1:-http://localhost:7071/api}"
curl -i "$BASE_URL/health"
