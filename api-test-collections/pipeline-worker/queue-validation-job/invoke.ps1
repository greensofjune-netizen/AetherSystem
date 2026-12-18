param(
    [Parameter(Mandatory = $true)][string]$RunId,
    [Parameter(Mandatory = $true)][string]$Token,
    [string]$ConnectionString = 'UseDevelopmentStorage=true'
)

$sample = Get-Content (Join-Path $PSScriptRoot 'sample-message.json') -Raw
$sample = $sample.Replace('__RUN_ID__', $RunId).Replace('__TOKEN__', $Token)
$encodedSample = [Convert]::ToBase64String([Text.Encoding]::UTF8.GetBytes($sample))
az storage message put `
    --connection-string $ConnectionString `
    --queue-name 'validation-runs' `
    --content $encodedSample
