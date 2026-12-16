param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method DELETE -Path "/api/workspaces/$WorkspaceId" -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId
