# AgriScan — levantar stack Docker desde deploy/
$ErrorActionPreference = "Stop"
$deployRoot = Split-Path -Parent $PSScriptRoot
Set-Location $deployRoot

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    $dockerExe = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
    if (Test-Path $dockerExe) {
        $env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
    } else {
        Write-Error "Docker no encontrado. Ejecuta scripts\instalar-docker-windows.ps1 o instala Docker Desktop."
    }
}

if (-not (Test-Path ".env")) {
    Copy-Item ".env.example" ".env"
    Write-Host "Creado .env desde .env.example"
}

Write-Host "Construyendo e iniciando AgriScan (puerto 5000)..." -ForegroundColor Cyan
docker compose up --build -d

if ($LASTEXITCODE -ne 0) { exit $LASTEXITCODE }

Start-Sleep -Seconds 5
Write-Host "`nEstado:" -ForegroundColor Cyan
docker compose ps

Write-Host "`nComprobando http://localhost:5000/ ..." -ForegroundColor Cyan
try {
    $r = Invoke-WebRequest -Uri "http://localhost:5000/" -UseBasicParsing -TimeoutSec 30
    Write-Host "[OK] HTTP $($r.StatusCode) - Interfaz web responde" -ForegroundColor Green
} catch {
    Write-Host "[!] Aún no responde. Primera vez puede tardar 2-5 min (descarga PyTorch). Logs:" -ForegroundColor Yellow
    Write-Host "  docker compose logs -f agriscan"
}

try {
    $api = Invoke-RestMethod -Uri "http://localhost:5000/api/history/stats" -TimeoutSec 15
    if ($api.ok) {
        Write-Host "[OK] API historial: total_runs=$($api.total_runs)" -ForegroundColor Green
    }
} catch {
    Write-Host "[!] API aún no lista (espera al healthcheck)" -ForegroundColor Yellow
}

Write-Host "`nAbrir: http://localhost:5000`nDetener: docker compose down`n" -ForegroundColor Cyan
