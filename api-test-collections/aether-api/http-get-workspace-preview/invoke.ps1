param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path "/api/workspaces/$WorkspaceId/preview" -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId
