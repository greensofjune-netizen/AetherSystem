param([string]$BaseUrl = 'http://localhost:8000', [string]$SessionCookie, [string]$WorkspaceId = 'replace-with-workspace-id')
$setup = & (Join-Path $PSScriptRoot '..\..\request.ps1') -Method PUT -Path '/api/files/index.html' -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId -BodyFile (Join-Path $PSScriptRoot 'sample-file.json')
if (($setup -join "`n") -notmatch 'HTTP 200') { throw 'Preview test could not seed index.html.' }
& (Join-Path $PSScriptRoot '..\..\request.ps1') -Method POST -Path '/api/preview/jobs' -BaseUrl $BaseUrl -SessionCookie $SessionCookie -WorkspaceId $WorkspaceId -BodyFile (Join-Path $PSScriptRoot 'sample-data.json')
