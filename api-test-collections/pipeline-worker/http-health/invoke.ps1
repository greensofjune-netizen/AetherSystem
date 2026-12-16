param([string]$BaseUrl = 'http://localhost:7071')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path '/api/health' -BaseUrl $BaseUrl
