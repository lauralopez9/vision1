# Despliegue en Dokploy — AgriScan

## Configuración recomendada

| Campo | Valor |
|-------|--------|
| Build context | Raíz de `deploy/` |
| Dockerfile | `Dockerfile` |
| Compose file | `docker-compose.yml` |
| Puerto contenedor | **5000** |
| Health check | HTTP `/` puerto 5000 |

## Variables mínimas (SQLite)

```
AGRISCAN_DB=sqlite
PORT=5000
GUNICORN_WORKERS=1
GUNICORN_THREADS=4
```

## Volúmenes persistentes

Montar en el servicio `agriscan`:

- `/app/proyecto_web/data`
- `/app/proyecto_web/history_media`

## MySQL externo

Si Dokploy provee MySQL:

```
AGRISCAN_DB=mysql
MYSQL_HOST=<host del servicio MySQL>
MYSQL_PORT=3306
MYSQL_USER=agriscan_user
MYSQL_PASSWORD=...
MYSQL_DATABASE=agriscan
```

Ejecutar una vez `proyecto_web/sql/mysql_init.sql` y `add_detection_items_table.sql` en esa base.

## Dominio HTTPS

Configurar el proxy de Dokploy hacia el puerto **5000** del contenedor. No hace falta contenedor nginx adicional: Flask sirve la UI y las APIs.
