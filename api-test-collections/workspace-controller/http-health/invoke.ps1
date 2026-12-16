param([string]$BaseUrl = 'http://localhost:8001')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path '/health' -BaseUrl $BaseUrl
