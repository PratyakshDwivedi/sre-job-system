# Cloud-Native Distributed Job Processing System with SRE Practices

Project scaffold for a simple distributed job processing system built with FastAPI, Redis, and a worker pool. Includes basic SRE observability: structured logging and Redis-backed metrics for jobs submitted, processed, and failed.

**Repository layout**

- api/: FastAPI service that accepts jobs and enqueues them to Redis.
- worker/: Worker process that BRPOPs jobs and processes them (simulated delay and failures).
- docker/: Dockerfiles for API and worker.
- docker-compose.yml: Brings up api, worker, and redis.

## Architecture

1. Client sends POST /job to the API with JSON payload.
2. API generates a UUID job ID and enqueues the job into Redis list `job_queue`.
3. Worker(s) block on `BRPOP job_queue` and process jobs as they arrive.
4. Worker updates Redis-backed metrics keys: `metrics:jobs_processed` and `metrics:jobs_failed`.
5. API exposes `/metrics` which reads the counters from Redis.

This design keeps the queue centralized (Redis) and allows many worker replicas to scale horizontally.

## Run locally (development, without Docker)

1. Start Redis (local) or use `docker run -p 6379:6379 redis:latest`.

2. API (in a virtualenv)

```bash
python -m venv .venv
source .venv/bin/activate  # Windows: .venv\Scripts\activate
cd api
pip install -r requirements.txt
uvicorn main:app --reload --host 0.0.0.0 --port 8000
```

3. Worker

```bash
cd worker
pip install -r requirements.txt
python worker.py
```

4. Submit a job

```bash
curl -X POST "http://localhost:8000/job" -H "Content-Type: application/json" -d '{"data": {"task": "example"}}'
```

5. View metrics

```bash
curl http://localhost:8000/metrics
```

## Run with Docker Compose

From the project root run:

```bash
docker-compose up --build
```

This will build `api` and `worker` images and start `redis`. API will be available at `http://localhost:8000`.

## SRE Observability

- Logging: Both API and worker use the Python `logging` module (INFO+).
- Metrics: Redis-backed counters for `jobs_submitted`, `jobs_processed`, and `jobs_failed`.

For production-grade monitoring, plug these counters into Prometheus or push them to a metrics backend. Add structured logs and correlation IDs for deeper tracing.

## Next steps / Improvements

- Add retries and dead-letter handling in the worker.
- Add healthchecks and readiness probes.
- Export metrics in Prometheus format.
- Add tests and CI pipeline.
