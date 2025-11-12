# Plataforma de Backups y Restauraciones

Este proyecto particiona la lógica de catálogos y operaciones de respaldo/restauración en microservicios independientes escritos en **Python (FastAPI)**, con comunicación asincrónica vía **Kafka** y coordinación HTTP resiliente (patrones *Retry* y *Circuit Breaker*). Toda la infraestructura se orquesta mediante **Docker Compose**.

## Arquitectura de Dominio

- **Servicio A – Catalog Service (`catalog_service/`)**
  Administra el catálogo de servidores, usuarios, bases de datos y programaciones. Publica eventos en Kafka para solicitar respaldos o restauraciones según la acción configurada en cada `schedule`.
- **Servicios del Dominio B – Data Protection**
  - **Backup Service (`backup_service/`)**: Consume eventos `backup-requests`, ejecuta el flujo de respaldo y expone una API para programar nuevos respaldos.
  - **Restore Service (`restore_service/`)**: Consume eventos `restore-requests`, ejecuta restauraciones y expone una API HTTP para dispararlas manualmente.

El servicio de catálogo se despliega con **dos réplicas**. Un **Load Balancer NGINX** (`load_balancer/`) distribuye todo el tráfico HTTP hacia estas réplicas.

## Servicios en `docker-compose.yml`

- `catalog-service-1` y `catalog-service-2` (FastAPI + Postgres)
- `catalog-lb` (NGINX en frente de las réplicas)
- `backup-service` (FastAPI + Postgres)
- `restore-service` (FastAPI + Postgres)
- `zookeeper`, `kafka` y `kafka-ui` para mensajería y monitoreo interactivo
- Bases de datos Postgres dedicadas: `catalog-db`, `backup-db`, `restore-db`
- `frontend`: interfaz estática de referencia

## Patrones Resilientes

Las llamadas HTTP desde Backup/Restore hacia el catálogo pasan por `catalog-lb` y emplean:

- **Retry** con `tenacity` (exponencial/backoff configurable).
- **Circuit Breaker** con `pybreaker` para evitar cascadas ante fallas prolongadas.

## Ejecución

1. Clona el repositorio y sitúate en la raíz.
2. Ajusta los archivos `.env` (cada servicio trae un `.env.example` con valores por defecto):

   ```bash
   cp catalog_service/.env.example catalog_service/.env
   cp backup_service/.env.example backup_service/.env
   cp restore_service/.env.example restore_service/.env
   ```

   Personaliza usuarios y contraseñas antes de desplegar.

3. Ejecuta:

   ```bash
   docker compose build
   docker compose up -d
   ```

4. Endpoints clave una vez levantado:

   - Catálogo (vía balanceador): `http://localhost:8081/api/v1`
   - Catálogo Swagger UI: `http://localhost:8081/docs`
   - Backups API: `http://localhost:8001/api/v1/backups`
   - Backups Swagger UI: `http://localhost:8001/docs`
   - Restores API: `http://localhost:8002/api/v1/restores`
   - Restores Swagger UI: `http://localhost:8002/docs`
   - Frontend estático: `http://localhost:3000`
   - Kafka UI: `http://localhost:8091`

Kafka auto-creará los tópicos `backup-requests` y `restore-requests`. Dentro de la red de Docker los servicios se conectan a Kafka usando `kafka:29092`.

Para detener todo:

```bash
docker compose down -v
```

> **Nota:** Los contenedores de Postgres incluyen scripts en `docker-entrypoint-initdb.d` que generan el esquema completo la primera vez que se crea el volumen. Si ya habías levantado la infraestructura y cambiaste el esquema, usa `docker compose down -v` para recrear los volúmenes y volver a ejecutar los scripts.

## Estructura

```
catalog_service/
backup_service/
restore_service/
load_balancer/
frontend/
docker-compose.yml
```

Cada microservicio incluye su `Dockerfile`, dependencias (`requirements.txt`) y código FastAPI en `app/`.

## Notas

- Los microservicios crean sus tablas automáticamente al iniciar.
- Las operaciones de backup/restore son simuladas; en un despliegue real se reemplazaría el `asyncio.sleep` por la integración con la herramienta corporativa correspondiente.
- Ajusta variables de entorno duplicando los `env.example` de cada servicio o sobreescribiendo valores en `docker-compose.yml`.
