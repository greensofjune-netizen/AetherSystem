$ErrorActionPreference = "Stop"
Invoke-WebRequest -UseBasicParsing -Method Get -Uri "http://127.0.0.1:8090/health" |
  Select-Object StatusCode, StatusDescription, Content |
  Format-List
