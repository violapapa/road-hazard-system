# ADR 0001: Redis and Celery for asynchronous processing

- Status: Accepted
- Date: 2026-06-30
- Roadmap phase: D

## Context

Dashcam video analysis will take much longer than an HTTP request should remain
open. The API must therefore publish work and return immediately while separate
workers execute frame extraction and inference. Phase D must prove that process
boundary before AI code is introduced.

The project already uses Redis 7.2, and later phases require observable task
states, retries, horizontal workers, and short-lived results.

## Decision

Use Celery 5.6 with Redis as both the message broker and result backend. Broker
messages use Redis database 0; results use database 1 and expire after one hour.
Tasks use JSON serialization, late acknowledgement, worker-loss rejection, UTC,
started-state tracking, and worker events. Flower is the optional operational
dashboard.

Application code depends on an `ITaskQueue` port. `CeleryTaskQueue` is the
Infrastructure adapter, keeping Celery and Redis out of Domain and Application
logic.

## Why not RabbitMQ

RabbitMQ provides richer routing, stronger queue-focused administration, and
more messaging-specific durability controls. Those strengths are valuable for
a large heterogeneous event platform, but this system currently has one task
pipeline and already requires Redis. Adding RabbitMQ would introduce another
stateful service without improving the Phase D or thesis requirements.

Redis plus Celery minimizes operational surface, supports the required worker
scaling and retry model, and makes task-state demonstrations straightforward.

## Consequences

- API requests do not wait for background processing.
- Workers can be scaled independently from FastAPI.
- Redis availability is required for publishing and reading task results;
  unavailable services produce HTTP 503 responses.
- Redis persistence and queue-loss behavior must be reviewed again during the
  Phase O production-hardening audit.
- RabbitMQ remains a viable future replacement because application code targets
  the queue port rather than Celery directly.
