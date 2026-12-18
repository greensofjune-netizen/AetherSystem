param([string]$BaseUrl = 'http://localhost:8000')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/auth/register' -BaseUrl $BaseUrl -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
