param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id', [string]$FilePath = 'debug/sample.txt')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method PUT -Path "/api/files/$FilePath" -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
