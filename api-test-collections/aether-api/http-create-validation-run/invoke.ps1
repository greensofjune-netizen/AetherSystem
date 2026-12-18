param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/validation-runs' -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
