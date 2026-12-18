param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$JobId = 'replace-with-job-id')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path "/api/jobs/$JobId/approve" -BaseUrl $BaseUrl -SessionCookie $SessionCookie
