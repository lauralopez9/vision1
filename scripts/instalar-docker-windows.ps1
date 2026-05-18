# AgriScan — instalación Docker Desktop + WSL2 (Windows 10/11)
# Ejecutar PowerShell COMO ADMINISTRADOR

$ErrorActionPreference = "Stop"

Write-Host "`n=== Instalación Docker para AgriScan ===`n" -ForegroundColor Cyan

$isAdmin = ([Security.Principal.WindowsPrincipal][Security.Principal.WindowsIdentity]::GetCurrent()).IsInRole([Security.Principal.WindowsBuiltInRole]::Administrator)
if (-not $isAdmin) {
    Write-Host "Ejecuta este script como Administrador (clic derecho -> Ejecutar como administrador)." -ForegroundColor Red
    exit 1
}

Write-Host "[1/4] Comprobando virtualización..." -ForegroundColor Cyan
$virt = (Get-CimInstance Win32_Processor).VirtualizationFirmwareEnabled
if ($virt) {
    Write-Host "  Virtualización en firmware: habilitada" -ForegroundColor Green
} else {
    Write-Host "  Habilita Intel VT-x / AMD-V en la BIOS/UEFI y vuelve a ejecutar." -ForegroundColor Red
    exit 1
}

Write-Host "[2/4] Instalando WSL (requerido por Docker Desktop)..." -ForegroundColor Cyan
wsl --install --no-distribution
if ($LASTEXITCODE -ne 0) {
    Write-Host "  Si WSL ya estaba parcialmente instalado, continúa tras reiniciar." -ForegroundColor Yellow
}

Write-Host "[3/4] Instalando Docker Desktop con winget..." -ForegroundColor Cyan
winget install -e --id Docker.DockerDesktop --accept-package-agreements --accept-source-agreements

Write-Host "[4/4] Post-instalación" -ForegroundColor Cyan
Write-Host @"

  1. REINICIA el equipo si Windows lo solicita (WSL).
  2. Abre 'Docker Desktop' desde el menú Inicio.
  3. Acepta términos; espera 'Docker Desktop is running'.
  4. En Docker Desktop: Settings -> General -> activa 'Start Docker Desktop when you log in'.
  5. Cierra y abre una terminal nueva, luego:

     cd deploy
     .\scripts\verificar-docker.ps1
     .\scripts\levantar-agriscan.ps1

"@ -ForegroundColor White

Write-Host "Descarga manual: https://docs.docker.com/desktop/setup/install/windows-install/`n" -ForegroundColor Gray
