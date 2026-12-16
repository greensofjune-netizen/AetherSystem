$ErrorActionPreference = "Stop"

$env:PGHOST = "aetheriasystem.postgres.database.azure.com"
$env:PGUSER = "greensofjune_gmail.com#EXT#@greensofjunegmail.onmicrosoft.com"
$env:PGPORT = "5432"
$env:PGDATABASE = "postgres"
$env:PGSSLMODE = "verify-full"
$env:PGSSLROOTCERT = "/etc/ssl/cert.pem"

$clientExitCode = 1
try {
    $tokenOutput = & az account get-access-token `
        --resource https://ossrdbms-aad.database.windows.net `
        --query accessToken `
        --output tsv

    if ($LASTEXITCODE -ne 0 -or [string]::IsNullOrWhiteSpace(($tokenOutput -join ""))) {
        throw "Could not get an Azure Database for PostgreSQL access token. Run az login and retry."
    }

    $env:PGPASSWORD = ($tokenOutput -join "").Trim()
    docker run --rm -it `
        -e PGHOST `
        -e PGUSER `
        -e PGPORT `
        -e PGDATABASE `
        -e PGSSLMODE `
        -e PGSSLROOTCERT `
        -e PGPASSWORD `
        postgres:16-alpine psql
    $clientExitCode = $LASTEXITCODE
}
finally {
    Remove-Item Env:PGPASSWORD -ErrorAction SilentlyContinue
}

exit $clientExitCode
