import os
import uuid
import json
import logging
from typing import Any, Dict

from fastapi import FastAPI, HTTPException, Request
from fastapi.responses import Response
from pydantic import BaseModel
import redis

from prometheus_client import (
    Counter,
    Gauge,
    generate_latest,
    CONTENT_TYPE_LATEST
)

# -----------------------------
# Logging
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("api")

# -----------------------------
# Env
# -----------------------------
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))

# -----------------------------
# Redis Connection
# -----------------------------
def get_redis_client():
    try:
        client = redis.Redis(
            host=REDIS_HOST,
            port=REDIS_PORT,
            db=0,
            decode_responses=True
        )
        client.ping()
        return client
    except Exception as e:
        logger.error(f"Redis connection failed: {e}")
        return None

# -----------------------------
# Prometheus Metrics
# -----------------------------
REQUEST_COUNT = Counter(
    "api_requests_total",
    "Total API Requests",
    ["method", "endpoint"]
)

JOB_SUBMITTED_COUNTER = Counter(
    "jobs_submitted_total",
    "Jobs submitted via API"
)

# 🔥 Redis-based Gauges (IMPORTANT)
JOBS_SUBMITTED_GAUGE = Gauge(
    "jobs_submitted_redis",
    "Jobs submitted (Redis)"
)

JOBS_PROCESSED_GAUGE = Gauge(
    "jobs_processed_total",
    "Jobs processed"
)

JOBS_FAILED_GAUGE = Gauge(
    "jobs_failed_total",
    "Jobs failed"
)

# -----------------------------
# App
# -----------------------------
app = FastAPI(title="SRE Job System API")

# -----------------------------
# Middleware
# -----------------------------
@app.middleware("http")
async def track_requests(request: Request, call_next):
    response = await call_next(request)
    REQUEST_COUNT.labels(
        method=request.method,
        endpoint=request.url.path
    ).inc()
    return response

# -----------------------------
# Model
# -----------------------------
class JobPayload(BaseModel):
    data: Dict[str, Any] = {}

# -----------------------------
# Routes
# -----------------------------

@app.get("/")
def root():
    return {"status": "ok"}

@app.get("/health")
def health():
    client = get_redis_client()
    return {"status": "healthy" if client else "unhealthy"}

# -----------------------------
# Submit Job
# -----------------------------
@app.post("/job")
def create_job(payload: JobPayload):
    client = get_redis_client()

    if client is None:
        raise HTTPException(status_code=503, detail="Redis unavailable")

    job_id = str(uuid.uuid4())

    job = {
        "id": job_id,
        "payload": payload.data
    }

    try:
        # push job to queue
        client.rpush("job_queue", json.dumps(job))

        # Redis metric
        client.incr("metrics:jobs_submitted")

        # Prometheus counter
        JOB_SUBMITTED_COUNTER.inc()

        logger.info(f"Job submitted | id={job_id}")

    except Exception:
        logger.exception("Job submission failed")
        raise HTTPException(status_code=500, detail="Failed to submit job")

    return {"job_id": job_id}

# -----------------------------
# Debug JSON Metrics
# -----------------------------
@app.get("/metrics")
def metrics():
    client = get_redis_client()

    if client is None:
        raise HTTPException(status_code=503, detail="Redis unavailable")

    return {
        "submitted": int(client.get("metrics:jobs_submitted") or 0),
        "processed": int(client.get("metrics:jobs_processed") or 0),
        "failed": int(client.get("metrics:jobs_failed") or 0),
    }

# -----------------------------
# 🔥 PROMETHEUS ENDPOINT (FINAL)
# -----------------------------
@app.get("/prometheus")
def prometheus_metrics():
    print("🔥 PROMETHEUS ENDPOINT CALLED")

    client = get_redis_client()

    if client:
        try:
            submitted = int(client.get("metrics:jobs_submitted") or 0)
            processed = int(client.get("metrics:jobs_processed") or 0)
            failed = int(client.get("metrics:jobs_failed") or 0)

            print(f"📊 Redis → submitted={submitted}, processed={processed}, failed={failed}")

            # 🔥 Update gauges
            JOBS_SUBMITTED_GAUGE.set(submitted)
            JOBS_PROCESSED_GAUGE.set(processed)
            JOBS_FAILED_GAUGE.set(failed)

        except Exception as e:
            logger.error(f"Metrics error: {e}")

    return Response(generate_latest(), media_type=CONTENT_TYPE_LATEST)