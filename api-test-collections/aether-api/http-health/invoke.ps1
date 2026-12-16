param([string]$BaseUrl = 'http://localhost:8000')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path '/api/health' -BaseUrl $BaseUrl
