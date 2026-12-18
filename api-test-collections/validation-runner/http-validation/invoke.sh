#!/usr/bin/env sh
curl -i -X POST "http://127.0.0.1:8090/validation" \
  -H "Content-Type: application/json" -d '{}'
