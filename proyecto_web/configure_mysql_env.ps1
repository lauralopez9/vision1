# Crea proyecto_web/.env a partir de la plantilla (solo si aun no existe).
$here = Split-Path -Parent $MyInvocation.MyCommand.Path
$example = Join-Path $here ".env.example"
$target = Join-Path $here ".env"
if (-not (Test-Path $example)) {
    Write-Error "No se encuentra .env.example en $here"
    exit 1
}
if (Test-Path $target) {
    Write-Host "Ya existe .env. Editalo con tus datos de MySQL:"
    Write-Host $target
    exit 0
}
Copy-Item -LiteralPath $example -Destination $target
Write-Host "Creado:"
Write-Host $target
Write-Host "Edita MYSQL_USER, MYSQL_PASSWORD y MYSQL_DATABASE si hace falta. Luego: python app.py"
