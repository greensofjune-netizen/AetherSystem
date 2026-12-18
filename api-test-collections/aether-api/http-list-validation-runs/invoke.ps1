param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = '')
$path = '/api/validation-runs'
if ($WorkspaceId) { $path += '?workspaceId=' + [uri]::EscapeDataString($WorkspaceId) }
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method GET -Path $path -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId
