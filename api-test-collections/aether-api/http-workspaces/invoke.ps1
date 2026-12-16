param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path '/api/workspaces' -BaseUrl $BaseUrl -SessionCookie $SessionCookie
