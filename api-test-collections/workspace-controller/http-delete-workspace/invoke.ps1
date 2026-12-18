param([string]$BaseUrl = 'http://localhost:8001', [string]$WorkspaceId = 'debug-workspace')
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method DELETE -Path "/workspaces/$WorkspaceId" -BaseUrl $BaseUrl
