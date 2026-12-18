param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method PUT -Path '/api/settings' -BaseUrl $BaseUrl -SessionCookie $SessionCookie -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
