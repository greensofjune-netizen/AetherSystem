param(
    [Parameter(Mandatory = $true)][string]$Method,
    [Parameter(Mandatory = $true)][string]$Path,
    [string]$BaseUrl = 'http://localhost:8000',
    [string]$SessionCookie,
    [string]$WorkspaceId,
    [string]$BodyFile
)

$parameters = @{
    Method = $Method
    Uri = $BaseUrl.TrimEnd('/') + $Path
    UseBasicParsing = $true
    ErrorAction = 'Stop'
}

if ($SessionCookie) {
    $uri = [uri]$parameters.Uri
    $webSession = New-Object Microsoft.PowerShell.Commands.WebRequestSession
    $cookie = New-Object System.Net.Cookie('aether_session', $SessionCookie, '/')
    $webSession.Cookies.Add($uri, $cookie)
    $parameters.WebSession = $webSession
}

if ($BodyFile) {
    $body = [System.IO.File]::ReadAllText($BodyFile)
    if ($WorkspaceId) {
        $body = $body.Replace('__WORKSPACE_ID__', $WorkspaceId)
    }
    $parameters.ContentType = 'application/json'
    $parameters.Body = $body
}

try {
    $response = Invoke-WebRequest @parameters
    Write-Output "HTTP $([int]$response.StatusCode)"
    if ($response.Headers['Set-Cookie']) {
        Write-Output "Set-Cookie: $($response.Headers['Set-Cookie'])"
    }
    $response.Content
} catch {
    $response = $_.Exception.Response
    if ($null -eq $response) {
        throw
    }
    Write-Output "HTTP $([int]$response.StatusCode)"
    $reader = New-Object System.IO.StreamReader($response.GetResponseStream())
    $reader.ReadToEnd()
    $reader.Dispose()
}
