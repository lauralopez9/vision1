# AgriScan — verificación del entorno Docker (Windows)
$ErrorActionPreference = "Continue"

Write-Host "`n=== AgriScan: verificación Docker ===`n" -ForegroundColor Cyan

function Test-Cmd($name) {
    $c = Get-Command $name -ErrorAction SilentlyContinue
    if ($c) { Write-Host "[OK] $name -> $($c.Source)" -ForegroundColor Green; return $true }
    Write-Host "[--] $name no está en PATH" -ForegroundColor Yellow
    return $false
}

$dockerPath = "C:\Program Files\Docker\Docker\resources\bin\docker.exe"
if (-not (Test-Cmd "docker") -and (Test-Path $dockerPath)) {
    $env:Path = "C:\Program Files\Docker\Docker\resources\bin;" + $env:Path
    Write-Host "[i] Docker añadido al PATH de esta sesión" -ForegroundColor Gray
}

if (Get-Command docker -ErrorAction SilentlyContinue) {
    docker --version
    docker compose version
    Write-Host "`n--- docker info (resumen) ---`n"
    docker info 2>&1 | Select-String -Pattern "Server Version|Operating System|Total Memory|Docker Root Dir"
    Write-Host "`n--- prueba hello-world ---`n"
    docker run --rm hello-world
    if ($LASTEXITCODE -eq 0) {
        Write-Host "`n[OK] Docker daemon operativo`n" -ForegroundColor Green
    } else {
        Write-Host "`n[!] Abre Docker Desktop y espera a que diga 'Engine running'`n" -ForegroundColor Red
    }
} else {
    Write-Host "[!] Docker no instalado. Sigue INSTALACION_DOCKER_WINDOWS.md`n" -ForegroundColor Red
}

Write-Host "--- WSL ---"
wsl --status 2>&1

Write-Host "`n=== Fin verificación ===`n"
