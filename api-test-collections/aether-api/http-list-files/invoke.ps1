param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
$query = [uri]::EscapeDataString($WorkspaceId)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path "/api/files?workspaceId=$query" -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId
