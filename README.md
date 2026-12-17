# BDM-1301 · Equipo 08 — Plataforma de Datos: Movilidad Urbana

> **Ciclo 2026-2** · Tema dual: SQL + NoSQL, n-capas, ETL, SPA React

---

## Tabla de contenidos
1. [Requisitos previos](#requisitos-previos)
2. [Configuración del entorno](#configuración-del-entorno)
3. [Levantar con Docker](#levantar-con-docker)
4. [Script de ingesta inicial](#script-de-ingesta-inicial)
5. [Pipeline ETL](#pipeline-etl)
6. [Ejecutar pruebas](#ejecutar-pruebas)
7. [Desarrollo local sin Docker](#desarrollo-local-sin-docker)
8. [Despliegue en Azure](#despliegue-en-azure)
9. [Estructura del proyecto](#estructura-del-proyecto)

---

## Requisitos previos

| Herramienta | Versión mínima |
|---|---|
| Docker Desktop | 4.x |
| Docker Compose | V2 (incluido con Docker Desktop) |
| Python | 3.12 (solo para correr seed/ETL fuera de Docker) |
| Node.js | 20 LTS (solo para desarrollo del frontend) |

---

## Configuración del entorno

```bash
cp .env.example .env
# Edita .env con tus valores (contraseñas, cadenas de conexión)
```

**Variables clave:**

| Variable | Descripción | Default |
|---|---|---|
| `DB_ENGINE` | `postgresql` o `sqlserver` | `postgresql` |
| `POSTGRES_*` | Host, puerto, DB, usuario, password | ver `.env.example` |
| `MONGO_URI` | URI completa de MongoDB | contenedor local |
| `ON_TIME_TOLERANCE_MINUTES` | Minutos para considerar "a tiempo" | `3` |
| `SEED_SOURCE_FILE` | Ruta a CSV opcional para la ingesta | vacío → datos CDMX built-in |
| `VITE_AZURE_MAPS_KEY` | Llave de Azure Maps (opcional) | vacío → OSM |

---

## Levantar con Docker

```bash
# Primera vez (construye imagen del backend)
docker compose up --build

# Desde la segunda vez
docker compose up

# Verificar que los tres servicios están healthy
docker compose ps

# Ver logs del backend
docker compose logs -f backend

# Detener todo
docker compose down
```

Los scripts SQL en `database/sql/` se ejecutan **automáticamente** al primer arranque de PostgreSQL (montados en `/docker-entrypoint-initdb.d/`).

---

## Script de ingesta inicial

El script carga datos semirrealistas de la ZMVM (Metro, Metrobús, Cablebús, rutas troncales). Es **idempotente**: si ya existen datos, registra una advertencia y no duplica filas.

```bash
# Con los contenedores corriendo:
docker compose exec backend python -m database.seed.seed_data

# O directamente desde tu máquina (requiere .env configurado):
cd <raíz del proyecto>
pip install -r backend/requirements.txt
python database/seed/seed_data.py
```

Para usar un archivo CSV propio:
```bash
SEED_SOURCE_FILE=./mi_archivo.csv python database/seed/seed_data.py
```

---

## Pipeline ETL

```bash
# Lanzar el ETL manualmente
docker compose exec backend python -m etl.etl_movilidad

# O desde la API (requiere backend corriendo)
curl -X POST http://localhost:8000/api/etl/run

# Explorar el notebook interactivo
cd etl
jupyter lab analisis_etl.ipynb

# Ejecutar el notebook de forma headless (smoke test)
jupyter nbconvert --to notebook --execute etl/analisis_etl.ipynb
```

---

## Ejecutar pruebas

```bash
# Instalar dependencias de test
pip install pytest pytest-asyncio httpx

# Pruebas unitarias (ETL transform, frontend utils)
pytest backend/tests/ -v

# Pruebas de integración (requieren contenedores corriendo)
docker compose up -d
pytest backend/tests/integration/ -v

# Pruebas del frontend
cd frontend
npm test
```

---

## Desarrollo local sin Docker

```bash
# 1. Levantar solo las bases de datos
docker compose up postgres mongodb -d

# 2. Backend
cd backend
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000

# 3. Frontend
cd frontend
npm install
npm run dev        # http://localhost:5173
```

---

## Despliegue en Azure

| Componente | Servicio Azure | Notas |
|---|---|---|
| PostgreSQL | Azure Database for PostgreSQL Flexible Server | Ajustar `POSTGRES_*` en App Settings |
| MongoDB | Azure Cosmos DB for MongoDB (vCore) | Ajustar `MONGO_URI` con cadena Cosmos |
| Backend | Azure Container Apps o App Service (Linux) | Imagen desde Azure Container Registry |
| Frontend | Azure Static Web Apps | `npm run build` → publicar `dist/` |

Ver comentarios en `.env.example` para las cadenas de conexión de Azure.

---

## Estructura del proyecto

```
bdm-movilidad-urbana/
├── .env.example          # Plantilla de variables de entorno
├── docker-compose.yml    # PostgreSQL + MongoDB + Backend
├── README.md
│
├── backend/
│   ├── Dockerfile
│   ├── requirements.txt
│   └── app/              # FastAPI (routers / services / repositories)
│
├── database/
│   ├── sql/              # Scripts SQL numerados (schema → ETL objects)
│   └── seed/             # Ingesta inicial semirrealista
│
├── etl/
│   ├── etl_movilidad.py  # Pipeline ETL reproducible
│   └── analisis_etl.ipynb
│
└── frontend/             # React 18 + Vite + MUI v5 + Chart.js + Leaflet
```
