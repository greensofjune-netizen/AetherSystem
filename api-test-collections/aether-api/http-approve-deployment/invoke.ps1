param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/deployments/approve' -BaseUrl $BaseUrl -SessionCookie $SessionCookie -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
