$ErrorActionPreference = "Stop"

$scriptDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$rootDir = Resolve-Path (Join-Path $scriptDir "..")

Set-Location $rootDir
docker compose up --build -d
docker compose ps

Write-Host "App is running at http://localhost:8000"
