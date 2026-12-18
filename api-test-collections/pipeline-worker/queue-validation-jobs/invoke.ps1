param(
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][string]$Token
)

& (Join-Path $PSScriptRoot '..\queue-validation-job\invoke.ps1') `
    -RunId $RunId `
    -Token $Token
