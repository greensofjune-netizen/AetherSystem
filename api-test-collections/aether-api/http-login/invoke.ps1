param([string]$BaseUrl = 'http://localhost:8000')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/auth/login' -BaseUrl $BaseUrl -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
