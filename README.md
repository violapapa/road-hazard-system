# Road Hazard Detection System

A local thesis project for detecting road hazards from uploaded dashcam footage, projecting detections onto GPS/map data, and supporting three operational roles: Operator, Planner, and Admin.

The system is designed as a production-style application, but this copy is intended to run locally on the laptop/workstation. No external deployment is required.

## Current status

The project is functionally complete for the local thesis/demo scope.

Implemented:

- Role-based authentication and authorization for `OPERATOR`, `PLANNER`, and `ADMIN`.
- Operator self-registration; login for all three roles; Admin-controlled role promotion.
- Vehicle calibration, MP4 + optional GPX upload, processing status, upload history, notifications, and support tickets.
- Asynchronous processing with Redis + Celery.
- AI pipeline contract for four hazard classes: `pothole`, `debris`, `pedestrian_at_risk`, and `flood`.
- Processing states: `PENDING`, `EXTRACTING`, `INFERENCE`, `COMPLETED`, and `FAILED`.
- Planner dashboard with map markers, heat layer, protected video playback, persistent hazard list per video, bounding-box/video synchronization, marker-to-video navigation, hazard resolution, and details including coordinates and zone.
- Planner reports with filters and CSV/PDF export.
- Admin user management, account status changes, role changes, AI configuration, audit log, support ticket management, and map-based zone management.
- User preferences including dark mode, notification preference, and Planner map style preference.
- Local demo video/GPX assets under `storage/demo-scenarios/`.

Not included anymore:

- Database backup management was intentionally removed from the Admin UI/functionality.
- Planner-owned coverage zones were removed. Zones are global planning/categorization areas managed by Admin.
- External production deployment is not required for this project.

## Architecture

```text
React 18 + TypeScript + Leaflet
              |
          FastAPI
              |
 PostgreSQL 16 + PostGIS
              |
        Redis + Celery
              |
 OpenCV / YOLOv8 / GPX processing
```

Backend structure:

- `backend/app/domain`: core entities, enums, value objects, interfaces, severity logic, and coordinate transformation.
- `backend/app/application`: DTOs, use cases, validation, report generation, and orchestration.
- `backend/app/infrastructure`: SQLAlchemy/PostGIS models and repositories, storage, JWT/bcrypt security, Celery, OpenCV, YOLO, and telemetry readers.
- `backend/app/presentation`: FastAPI routers, dependencies, RBAC, and error handling.

Frontend structure:

- `frontend/src/pages`: role-specific pages.
- `frontend/src/components`: layout, protected routes, notifications, Planner map/video components, and Admin zone map.
- `frontend/src/api`: typed API clients.
- `frontend/src/store`: authentication/session state.

## Main role behavior

### Operator

Operators can:

- Create an account from the registration page.
- Sign in after their account is active.
- Register/update their vehicle and camera calibration.
- Upload `.mp4` dashcam footage and optional `.gpx` telemetry.
- See processing status and upload history.
- Delete their own uploaded videos.
- Create support tickets.
- Receive notifications when processing completes or fails.

Recommended vehicle calibration for demo uploads:

- Mount height: `1.50 m`
- Downward tilt: `12.00 degrees`
- Horizontal field of view: `90.00 degrees`

### Planner

Planners can:

- View hazard markers and heatmap.
- Open processed videos and inspect detections.
- See hazards persist in a list after they first appear in the video.
- Click hazards/bounding boxes/markers to understand which video moment and map location belong together.
- Filter hazards by class, severity, date, and Admin-defined zone.
- Mark completed maintenance hazards as resolved so they leave the active map while remaining in the database and audit history.
- Export reports as CSV or PDF.
- Create support tickets.

Planners cannot create, edit, or delete map zones.

### Admin

Admins can:

- Activate, suspend, deactivate, and change user roles.
- Manage global map zones from the Admin zone map.
- Configure AI thresholds, severity bands, class weights, deduplication distance, and video retention days.
- Review audit logs.
- Manage support tickets.

Admin actions are recorded in the audit log where relevant.

## Environment setup

Required tools:

- Docker Desktop
- Python `3.11`
- Node `20`
- pnpm `9.15.9`
- FFmpeg

Create your local environment file:

```powershell
Copy-Item .env.example .env
```

Then edit `.env` and replace all placeholder values.

Important variables:

```dotenv
POSTGRES_DB=road_hazard_system
POSTGRES_USER=road_hazard_user
POSTGRES_PASSWORD=your_local_database_password
POSTGRES_PORT=5432
DATABASE_URL=postgresql+asyncpg://road_hazard_user:your_local_database_password@127.0.0.1:5432/road_hazard_system

JWT_SECRET_KEY=use_a_random_secret_with_at_least_32_characters

SEED_ADMIN_PASSWORD=your_admin_password_at_least_12_chars
SEED_OPERATOR_PASSWORD=your_operator_password_at_least_12_chars
SEED_PLANNER_PASSWORD=your_planner_password_at_least_12_chars

AI_PIPELINE_MODE=mock
AI_MODEL_WEIGHTS_PATH=backend/app/infrastructure/ai/weights/best.pt
```

For the easiest demo, keep:

```dotenv
AI_PIPELINE_MODE=mock
```

Use real YOLO inference only if the trained weights file exists at the configured path:

```dotenv
AI_PIPELINE_MODE=real
AI_MODEL_WEIGHTS_PATH=backend/app/infrastructure/ai/weights/best.pt
```

## How to run locally

Open PowerShell in the project root:

```powershell
cd C:\Users\viola\Desktop\road-hazard-system
```

Start PostgreSQL/PostGIS and Redis:

```powershell
docker compose up -d postgres redis
```

Prepare the backend:

```powershell
cd backend
py -3.11 -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install --upgrade pip
python -m pip install -r requirements-dev.txt
python -m pip install -r requirements-ai.txt
python -m alembic upgrade head
python -m scripts.seed_phase_c
```

Start the API in the same backend virtual environment:

```powershell
python -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
```

Open a second PowerShell terminal for the Celery worker:

```powershell
cd C:\Users\viola\Desktop\road-hazard-system\backend
.\.venv\Scripts\Activate.ps1
python -m celery -A worker.celery_app:celery_app worker --loglevel=INFO --pool=solo
```

Open a third PowerShell terminal for Celery Beat:

```powershell
cd C:\Users\viola\Desktop\road-hazard-system\backend
.\.venv\Scripts\Activate.ps1
python -m celery -A worker.celery_app:celery_app beat --loglevel=INFO
```

Open a fourth PowerShell terminal for the frontend:

```powershell
cd C:\Users\viola\Desktop\road-hazard-system\frontend
corepack pnpm@9.15.9 install --frozen-lockfile
corepack pnpm@9.15.9 dev
```

Then open:

- Frontend: `http://127.0.0.1:5173`
- API docs: `http://127.0.0.1:8000/docs`
- Health check: `http://127.0.0.1:8000/health`

## Seed accounts

Running:

```powershell
python -m scripts.seed_phase_c
```

creates or updates one local account per role:

| Role | Email | Password source |
|---|---|---|
| Admin | `admin.phaseb@example.test` | `.env` value `SEED_ADMIN_PASSWORD` |
| Operator | `operator.phaseb@example.test` | `.env` value `SEED_OPERATOR_PASSWORD` |
| Planner | `planner.phaseb@example.test` | `.env` value `SEED_PLANNER_PASSWORD` |

If the seed passwords do not work, re-check `.env`, make sure each seed password has at least 12 characters, then rerun:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.seed_phase_c
```

You can also create a new Operator from the registration page. Planner access is assigned by Admin through the user-management page. Admin accounts are created through the local seed script or direct database administration for this local thesis setup.

## Demo assets

Local demo files are stored here:

```text
storage/demo-scenarios/
storage/demo-scenarios/bulk-10/
```

Each demo pair contains:

- one `.mp4` video
- one matching `.gpx` coordinate file

Use them from the Operator upload page to populate the system with examples. For a good demo flow:

1. Sign in as Operator.
2. Go to vehicle calibration and make sure an active vehicle exists.
3. Upload an `.mp4` file and its matching `.gpx`.
4. Wait until status becomes `COMPLETED`.
5. Sign in as Planner and inspect the map, markers, video, bounding boxes, and reports.
6. Sign in as Admin to manage users, zones, configuration, tickets, and audit logs.

## AI configuration

The Admin AI configuration page stores runtime values in the database. Workers read these values for every task, so a restart is not required after changing them.

Configuration fields:

- Confidence threshold: minimum detection confidence accepted as a hazard.
- Deduplication distance: distance in meters used to avoid saving repeated same-class hazards too close together.
- Low severity maximum and medium severity maximum: score boundaries for severity labels.
- Video retention days: retention setting used by scheduled cleanup logic.
- Hazard class weights: class-specific severity multipliers.

The default local mode is `mock`, which gives predictable demonstration results. The `real` mode uses YOLOv8 weights and the actual frame extraction/inference pipeline.

## Map zones

Zones are global map polygons used to categorize hazards spatially.

- Admin creates, renames, and deletes zones.
- Planner can view zones and filter reports by zone.
- Hazards show the zone they belong to in details when coordinates fall inside a defined zone.

This matches the final design decision: zones are administrative planning categories, not private Planner profile settings.

## Verification commands

Backend:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m ruff format --check app worker scripts tests
python -m ruff check app worker scripts tests
python -m pytest -q
python -m alembic check
python -m scripts.benchmark_hazards
```

Frontend:

```powershell
cd frontend
corepack pnpm@9.15.9 typecheck
corepack pnpm@9.15.9 lint
corepack pnpm@9.15.9 test
corepack pnpm@9.15.9 build
```

Evidence and supporting documentation:

- [System testing evidence](docs/system-testing.md)
- [RBAC matrix](docs/security-rbac-matrix.md)
- [Demo scenario](docs/demo-scenario.md)
- [Reproducibility notes](docs/reproducibility.md)
- [AI training notes](ml/README.md)

## Troubleshooting

### `http://127.0.0.1:5173` does not open

Make sure the frontend dev server is running:

```powershell
cd frontend
corepack pnpm@9.15.9 dev
```

The terminal should show a local Vite URL.

### Login fails for seed users

Rerun the seed script after confirming the `.env` password variables:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m scripts.seed_phase_c
```

### Upload stays queued

Make sure Redis and the Celery worker are running:

```powershell
docker compose up -d redis
cd backend
.\.venv\Scripts\Activate.ps1
python -m celery -A worker.celery_app:celery_app worker --loglevel=INFO --pool=solo
```

### API cannot connect to the database

Make sure Docker containers are running:

```powershell
docker compose ps
```

Then apply migrations again:

```powershell
cd backend
.\.venv\Scripts\Activate.ps1
python -m alembic upgrade head
```

### Real AI mode fails

Check that the weights file exists:

```powershell
Test-Path backend/app/infrastructure/ai/weights/best.pt
```

If it does not exist, use mock mode:

```dotenv
AI_PIPELINE_MODE=mock
```

Then restart the API and Celery worker so they reload `.env`.

## Optional production-style compose

The repository still includes a production-style Compose/Nginx setup for completeness:

```powershell
docker compose -f docker-compose.prod.yml up -d --build --scale worker=3
```

For this local thesis project, the recommended path is the local development run described above.
