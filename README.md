# AgriScan — despliegue Docker (producción)

Paquete **autónomo** para GitHub, Dokploy y `docker compose up`.  
Incluye backend Flask, interfaz web (HTML/CSS/JS servidos por Flask), YOLOv9 e historial.

> **Nota:** No hay frontend React/Vite. La UI está en `proyecto_web/templates/` y `proyecto_web/static/`. Un único contenedor expone todo en el puerto **5000**.

## Estructura Docker

```
deploy/
├── Dockerfile                 # Imagen app (Python + YOLOv9 + Gunicorn)
├── docker-compose.yml         # Servicio agriscan (SQLite por defecto)
├── docker-compose.mysql.yml   # Opcional: MySQL + dependencias
├── gunicorn.conf.py
├── docker/entrypoint.sh
├── .env.example               # Variables para Compose
├── requirements.txt
├── proyecto_web/              # Código Flask + assets
└── modelos_entrenados/yolov9/pesos/best.pt
```

## Requisitos

- Docker 24+ y Docker Compose v2
- ~2 GB RAM libre (PyTorch CPU + modelo)
- Linux recomendado (Dokploy)

## Inicio rápido (SQLite)

```bash
cd deploy
cp .env.example .env
docker compose up --build -d
```

Abrir: **http://localhost:5000**

Logs:

```bash
docker compose logs -f agriscan
```

Detener:

```bash
docker compose down
```

## Con MySQL

```bash
cp .env.example .env
# Editar .env: contraseñas MYSQL_*
docker compose -f docker-compose.yml -f docker-compose.mysql.yml --profile mysql up --build -d
```

En `.env`:

```env
AGRISCAN_DB=mysql
MYSQL_HOST=mysql
MYSQL_USER=agriscan_user
MYSQL_PASSWORD=tu_clave
MYSQL_DATABASE=agriscan
MYSQL_ROOT_PASSWORD=clave_root
```

## Puertos y volúmenes

| Recurso | Valor |
|---------|--------|
| Puerto HTTP | **5000** (variable `PORT` en host) |
| Volumen `agriscan_data` | SQLite / metadatos (`proyecto_web/data`) |
| Volumen `agriscan_history` | Imágenes del historial |
| Volumen `agriscan_uploads` | Subidas temporales |

## Variables de entorno

| Variable | Descripción |
|----------|-------------|
| `PORT` | Puerto publicado en el host (default `5000`) |
| `AGRISCAN_DB` | `sqlite` \| `mysql` \| `auto` |
| `MYSQL_*` | Conexión MySQL si aplica |
| `GUNICORN_WORKERS` | Dejar en `1` (un proceso con el modelo en RAM) |
| `GUNICORN_THREADS` | Hilos por petición (default `4`) |
| `GUNICORN_TIMEOUT` | Timeout inferencia (default `300` s) |

## Dokploy

1. **Repositorio:** subir solo la carpeta `deploy/` o fijar **Root directory** / **Build context** = `deploy`.
2. **Tipo:** Docker Compose o Dockerfile.
3. **Compose file:** `docker-compose.yml`.
4. **Puerto del contenedor:** `5000`.
5. **Dominio:** asignar en Dokploy; proxy HTTPS hacia el puerto 5000.
6. **Volúmenes persistentes** (recomendado):
   - `/app/proyecto_web/data`
   - `/app/proyecto_web/history_media`
7. **Variables:** copiar desde `.env.example` en el panel de Dokploy.
8. **Health check:** GET `http://127.0.0.1:5000/` (ya definido en Compose).

Sin MySQL: `AGRISCAN_DB=sqlite`.  
Con MySQL gestionado aparte: apuntar `MYSQL_HOST` al servicio de base de datos de Dokploy.

## Desarrollo local sin Docker

```bash
cd deploy
pip install torch torchvision --index-url https://download.pytorch.org/whl/cpu
pip install -r requirements.txt
cd proyecto_web
cp .env.example .env
python app.py
```

## Comprobaciones

```bash
# Estado
docker compose ps

# Salud HTTP
curl -s -o /dev/null -w "%{http_code}" http://localhost:5000/

# API historial
curl -s http://localhost:5000/api/history/stats
```

## Qué no incluye esta carpeta

Datasets, métricas y scripts de investigación están en la **raíz del repositorio académico**, fuera de `deploy/`.
