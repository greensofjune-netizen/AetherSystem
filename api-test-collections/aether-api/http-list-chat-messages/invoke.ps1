param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
$query = [uri]::EscapeDataString($WorkspaceId)
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path "/api/chat/messages?workspaceId=$query" -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId
