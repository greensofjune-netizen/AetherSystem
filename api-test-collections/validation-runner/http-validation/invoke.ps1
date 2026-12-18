$ErrorActionPreference = "Stop"
Invoke-WebRequest -UseBasicParsing -Method Post -ContentType "application/json" `
  -Uri "http://127.0.0.1:8090/validation" -Body '{}'
