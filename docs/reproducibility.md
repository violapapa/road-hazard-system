# Reproducible deployment

## Development profile

1. Install Docker Desktop, Python 3.11, Node 20, and pnpm 9.15.9.
2. Copy `.env.example` to `.env`; replace every example password/secret.
3. Run `docker compose up -d postgres redis`.
4. In `backend/`, create `.venv`, install `requirements-dev.txt` and optionally `requirements-ai.txt`, then run `python -m alembic upgrade head` and `python -m scripts.seed_phase_c`.
5. Start Uvicorn, one or more Celery workers, and Celery Beat. In `frontend/`, run `pnpm install --frozen-lockfile && pnpm dev`.
6. Verify with `pytest`, Ruff, TypeScript, ESLint, Vitest, and the production frontend build.

## TLS production profile

1. Set `PUBLIC_HOST`, strong PostgreSQL/JWT values, and production seed policy in `.env`.
2. Put a valid certificate and key at `deployment/tls/fullchain.pem` and `deployment/tls/privkey.pem` (the directory is intentionally not committed).
3. Supply the trained four-class weights or retain documented mock mode.
4. Run `docker compose -f docker-compose.prod.yml up -d --build --scale worker=3`.
5. Confirm HTTPS redirect, `/health`, worker readiness, Beat schedule, and that direct API/database/Redis ports are not published.

The `migrate` service completes before API startup. Named volumes preserve PostGIS, Redis, and protected application storage. Nginx is the only externally published service.
