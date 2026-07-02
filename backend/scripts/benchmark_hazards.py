"""Transactional 10k-row PostGIS benchmark; all synthetic rows are rolled back."""

import asyncio
import json
import time
from pathlib import Path

from sqlalchemy import text

from app.infrastructure.database.session import engine

ROW_COUNT = 10_000


async def main() -> None:
    async with engine.connect() as connection:
        transaction = await connection.begin()
        try:
            owner_id = (
                await connection.execute(text("SELECT id FROM users LIMIT 1"))
            ).scalar_one_or_none()
            class_id = (
                await connection.execute(
                    text("SELECT id FROM hazard_classes WHERE code='pothole'")
                )
            ).scalar_one()
            if owner_id is None:
                raise RuntimeError("Run the local seed first; one user is required.")
            video_id = (
                await connection.execute(
                    text("""
                INSERT INTO video_uploads (id, operator_id, video_file_path, original_filename, file_size_bytes, has_gps, current_status)
                VALUES (gen_random_uuid(), :owner, 'benchmark.mp4', 'benchmark.mp4', 1, true, 'COMPLETED') RETURNING id
            """),
                    {"owner": owner_id},
                )
            ).scalar_one()
            task_id = (
                await connection.execute(
                    text("""
                INSERT INTO processing_tasks (id, video_upload_id, attempt_number, is_active, status)
                VALUES (gen_random_uuid(), :video, 1, false, 'COMPLETED') RETURNING id
            """),
                    {"video": video_id},
                )
            ).scalar_one()
            frame_id = (
                await connection.execute(
                    text("""
                INSERT INTO video_frames (id, processing_task_id, frame_number, frame_timestamp_seconds)
                VALUES (gen_random_uuid(), :task, 0, 0) RETURNING id
            """),
                    {"task": task_id},
                )
            ).scalar_one()
            await connection.execute(
                text("""
                INSERT INTO hazards (id, frame_id, processing_task_id, hazard_class_id,
                    confidence_score, bbox_x, bbox_y, bbox_width, bbox_height,
                    severity_score, severity_level, location_point, detected_at)
                SELECT gen_random_uuid(), :frame_id, :task_id, :class_id, 0.9,
                    10, 10, 20, 20, (n % 1000)::numeric / 1000,
                    CASE WHEN n % 3 = 0 THEN 'HIGH'::severity_level WHEN n % 3 = 1 THEN 'MEDIUM'::severity_level ELSE 'LOW'::severity_level END,
                    ST_SetSRID(ST_MakePoint(19.80 + (n % 100)::float / 10000, 41.32 + (n % 100)::float / 10000), 4326)::geography,
                    now() - (n || ' seconds')::interval
                FROM generate_series(1, :rows) n
            """),
                {
                    "frame_id": frame_id,
                    "task_id": task_id,
                    "class_id": class_id,
                    "rows": ROW_COUNT,
                },
            )
            await connection.execute(text("ANALYZE hazards"))
            plans = {}
            queries = {
                "priority": "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM hazards ORDER BY severity_score DESC, detected_at DESC LIMIT 100",
                "severity": "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT id FROM hazards WHERE severity_level='HIGH' ORDER BY detected_at DESC LIMIT 100",
                "spatial": "EXPLAIN (ANALYZE, BUFFERS, FORMAT JSON) SELECT count(*) FROM hazards WHERE ST_DWithin(location_point, ST_SetSRID(ST_MakePoint(19.805,41.325),4326)::geography, 10)",
            }
            started = time.perf_counter()
            for name, sql in queries.items():
                plan = (await connection.execute(text(sql))).scalar_one()[0]
                plans[name] = {
                    "execution_ms": plan["Execution Time"],
                    "plan": plan["Plan"],
                }
            wall_ms = (time.perf_counter() - started) * 1000
            result = {
                "rows": ROW_COUNT,
                "three_query_wall_ms": round(wall_ms, 3),
                "queries": plans,
            }
            output = (
                Path(__file__).resolve().parents[2]
                / "docs"
                / "evidence"
                / "hazard-benchmark.json"
            )
            output.parent.mkdir(parents=True, exist_ok=True)
            output.write_text(json.dumps(result, indent=2), encoding="utf-8")
            print(
                json.dumps(
                    {
                        "rows": ROW_COUNT,
                        "three_query_wall_ms": round(wall_ms, 3),
                        "execution_ms": {
                            key: value["execution_ms"] for key, value in plans.items()
                        },
                    },
                    indent=2,
                )
            )
        finally:
            await transaction.rollback()
    await engine.dispose()


if __name__ == "__main__":
    asyncio.run(main())
