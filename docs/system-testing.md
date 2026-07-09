# System testing evidence

Date: 30 June 2026, updated 1 July 2026. Host: Windows 10/11, Python 3.11, PostgreSQL 16/PostGIS 3.4, Redis 7.2, Node 24 used for verification (the supported frontend runtime remains Node 20).

## Functional regression

- Backend: 72 tests plus 17 enum subtests passed, including the negative RBAC matrix and Planner hazard-resolution lifecycle.
- Frontend: TypeScript, ESLint, Vitest, and the Vite production build pass.
- Database: Alembic upgraded through `e6a4c8d21f90`; no ORM `create_all()` path exists.
- Containers: clean Node 20 frontend, lean API, and CPU-only AI worker images built successfully; API and worker imports ran as unprivileged UID 10001.
- Dynamic configuration: an API test changes `confidence_threshold` to 0.61 and proves a fresh `AIPipelineRepository.get_config()` call observes 0.61 without a worker restart. The mutation appears in `audit_logs`.

## NFR1 performance

The transactional benchmark in `backend/scripts/benchmark_hazards.py` inserted 10,000 synthetic geolocated hazards, ran `ANALYZE`, collected JSON `EXPLAIN (ANALYZE, BUFFERS)` plans, and rolled every synthetic row back.

| Query | Execution | Index evidence | NFR target |
|---|---:|---|---:|
| Priority, top 100 | 0.057 ms | `ix_hazards_priority` Index Scan | < 1,500 ms |
| HIGH severity, newest 100 | 0.070 ms | `ix_hazards_severity_detected` Index Scan | < 1,500 ms |
| Hazards within 10 m | 5.091 ms | `ix_hazards_location_gist` Bitmap Index Scan | < 1,500 ms |

All three queries together took 13.383 ms at the client. The full machine-readable plans are in `docs/evidence/hazard-benchmark.json`.

An exact 524,288,000-byte MP4 was sent through the streaming multipart endpoint with a fixed-rate client. It returned `202 Accepted` in 6.258 seconds at an observed 79.893 MiB/s. The accepted response reported the exact byte count and the required missing-GPX warning. The test record was soft-deleted and the 500 MiB fixture was removed after verification.

## NFR4 scalability

Three independent Celery workers consumed five simultaneous video uploads. API acceptance took 0.445 seconds and all five mock processing tasks completed in 6.635 seconds. Distribution from worker event logs was 2 / 2 / 1, proving that work was shared rather than serialized by one process.

## NFR2 security

- Negative role combinations and anonymous requests are automated; the authoritative matrix is `docs/security-rbac-matrix.md`.
- Stored videos have no static mount or public filesystem URL. Planner/Admin content is returned only by an authenticated endpoint.
- Production traffic is terminated by Nginx with TLS 1.2/1.3, HSTS, security headers, authentication rate limiting, and no request buffering for large uploads.
- The API image runs as UID 10001. PostgreSQL, Redis, API, workers, and storage are not published directly in the production Compose topology.

## Scientific limitation

Phase F uses the compact CC BY 4.0 Roboflow `segmentation-k4eoh` v3 source, whose pothole, debris, person/injured-person, and flood aliases are remapped into the required four-class detector. The pipeline excluded 253 augmented duplicates, split 223 unique source images 156/44/23, and trained YOLOv8n for 30 CPU epochs in 0.258 hours. The untouched test set measured mAP@0.5=0.293, mAP@0.5-0.95=0.133, precision=0.573, and recall=0.295. The 6.2 MB `best.pt` is installed for real runtime mode. This is proof-of-concept accuracy: debris had zero test recall, and pedestrian-at-risk recall was 0.125, with only 5 and 8 test instances respectively. The complete machine-readable record is in `docs/evidence/phase-f-test-metrics.json`.

## Thesis artifact limitation

The user explicitly excluded thesis-document bookmark repair from project completion. UI screenshots remain optional because no in-app or Chrome browser target was attached during verification.
