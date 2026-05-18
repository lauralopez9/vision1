# Instalación Docker en Windows — AgriScan

## Estado detectado en tu equipo

| Componente | Estado |
|------------|--------|
| `docker` en PATH | No instalado |
| Docker Desktop | No encontrado en ruta estándar |
| WSL2 | **No instalado** (obligatorio para Docker Desktop actual) |
| winget | Disponible |
| App AgriScan (Python local) | OK — `best.pt` accesible |

Hasta instalar Docker **no** podrás ejecutar `docker compose up`. La app sí puede probarse sin Docker (ver abajo).

---

## Paso 1 — Habilitar virtualización

1. Reinicia y entra a la BIOS/UEFI (F2, F10, Del según fabricante).
2. Activa **Intel Virtualization Technology** o **AMD-V**.
3. En Windows: Administrador de tareas → Rendimiento → CPU → «Virtualización: Habilitada».

---

## Paso 2 — Instalar WSL2

PowerShell **como administrador**:

```powershell
wsl --install
```

Reinicia si Windows lo pide. Opcional: solo Ubuntu por defecto.

Documentación: https://learn.microsoft.com/es-es/windows/wsl/install

---

## Paso 3 — Instalar Docker Desktop

### Opción A — Script del proyecto (admin)

```powershell
cd deploy\scripts
.\instalar-docker-windows.ps1
```

### Opción B — winget (admin)

```powershell
winget install -e --id Docker.DockerDesktop --accept-package-agreements --accept-source-agreements
```

### Opción C — Manual

1. Descarga: https://www.docker.com/products/docker-desktop/
2. Instala **Docker Desktop for Windows**.
3. Marca **Use WSL 2 instead of Hyper-V** si aparece.
4. Reinicia y abre Docker Desktop hasta ver **Engine running**.

---

## Paso 4 — Verificar instalación

Nueva terminal (normal):

```powershell
cd c:\Users\ll529\OneDrive\Documentos\visionLopezPerdomo\deploy
.\scripts\verificar-docker.ps1
```

Debe mostrar:

```text
docker --version
Docker Compose version v2.x
[OK] Docker daemon operativo
```

Prueba manual:

```powershell
docker --version
docker compose version
docker run --rm hello-world
```

---

## Paso 5 — Levantar AgriScan

```powershell
cd deploy
copy .env.example .env
.\scripts\levantar-agriscan.ps1
```

O manualmente:

```powershell
docker compose up --build -d
docker compose ps
docker compose logs -f agriscan
```

**URL:** http://localhost:5000

| Prueba | Comando / URL |
|--------|----------------|
| Interfaz | http://localhost:5000 |
| API historial | http://localhost:5000/api/history/stats |
| Detener | `docker compose down` |

La primera build tarda **5–15 minutos** (PyTorch + dependencias).

---

## Prueba sin Docker (mientras instalas)

```powershell
cd deploy
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cd proyecto_web
python app.py
```

Abre http://127.0.0.1:5000

---

## Problemas frecuentes

| Error | Solución |
|-------|----------|
| `docker` no reconocido | Reinicia terminal; abre Docker Desktop |
| WSL no instalado | `wsl --install` como admin + reinicio |
| Virtualization disabled | Activar en BIOS |
| Puerto 5000 en uso | En `.env` pon `PORT=5001` y usa http://localhost:5001 |
| Build muy lento | Normal la primera vez; revisa `docker compose logs agriscan` |
| Healthcheck failing | Espera 2–3 min; modelo YOLO carga al primer request |

---

## Dokploy

Cuando Docker local funcione, el mismo `docker-compose.yml` del repo [vision1](https://github.com/lauralopez9/vision1) sirve en Dokploy (puerto **5000**, volúmenes `data` e `history_media`).
