param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/auth/logout' -BaseUrl $BaseUrl -SessionCookie $SessionCookie
