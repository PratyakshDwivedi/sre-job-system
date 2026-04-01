import os
import time
import json
import logging
import random
import signal
import sys

import redis

# -----------------------------
# Logging Configuration
# -----------------------------
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s | %(levelname)s | %(name)s | %(message)s"
)
logger = logging.getLogger("worker")

# -----------------------------
# Environment Variables
# -----------------------------
REDIS_HOST = os.getenv("REDIS_HOST", "redis")
REDIS_PORT = int(os.getenv("REDIS_PORT", "6379"))
QUEUE_NAME = "job_queue"

# -----------------------------
# Graceful Shutdown
# -----------------------------
shutdown_flag = False

def handle_shutdown(signum, frame):
    global shutdown_flag
    logger.info("Shutdown signal received...")
    shutdown_flag = True

signal.signal(signal.SIGINT, handle_shutdown)
signal.signal(signal.SIGTERM, handle_shutdown)

# -----------------------------
# Redis Connection with Retry
# -----------------------------
def connect_redis():
    while True:
        try:
            client = redis.Redis(
                host=REDIS_HOST,
                port=REDIS_PORT,
                db=0,
                decode_responses=True
            )
            client.ping()

            logger.info(f"Connected to Redis at {REDIS_HOST}:{REDIS_PORT}")

            # ✅ Initialize metrics if not present
            client.setnx("metrics:jobs_processed", 0)
            client.setnx("metrics:jobs_failed", 0)
            client.setnx("metrics:jobs_submitted", 0)

            return client

        except Exception as e:
            logger.error(f"Redis connection failed: {e}, retrying in 2s...")
            time.sleep(2)

# -----------------------------
# Process Job
# -----------------------------
def process_job(job: dict, client: redis.Redis):
    job_id = job.get("id")

    logger.info(f"Processing job | id={job_id}")

    delay = random.uniform(1, 3)
    time.sleep(delay)

    # 🔴 Simulate failure (20%)
    if random.random() < 0.9   :
        logger.error(f"Job FAILED | id={job_id}")

        try:
            client.incr("metrics:jobs_failed")
            logger.info("🔥 Incremented FAILED")
        except Exception as e:
            logger.error(f"Redis error: {e}")

        return False

    # ✅ Success case
    logger.info(f"Job SUCCESS | id={job_id}")

    try:
        client.incr("metrics:jobs_processed")
        logger.info("🔥 Incremented PROCESSED")
    except Exception as e:
        logger.error(f"Redis error: {e}")

    return True

# -----------------------------
# Main Worker Loop
# -----------------------------
def main():
    client = connect_redis()

    logger.info("Worker started. Waiting for jobs...")

    while not shutdown_flag:
        try:
            item = client.brpop(QUEUE_NAME, timeout=5)

            if not item:
                continue

            _, payload = item

            try:
                job = json.loads(payload)
            except Exception:
                logger.exception(f"Invalid job payload: {payload}")
                client.incr("metrics:jobs_failed")
                continue

            job_id = job.get("id")

            logger.info(f"Job received | id={job_id}")

            process_job(job, client)

            # 🔥 DEBUG: print current metrics
            try:
                processed = client.get("metrics:jobs_processed")
                failed = client.get("metrics:jobs_failed")

                logger.info(f"📊 METRICS → processed={processed}, failed={failed}")
            except Exception:
                pass

        except Exception as e:
            logger.exception(f"Worker loop error: {e}")
            time.sleep(1)

    logger.info("Worker shutting down gracefully...")
    sys.exit(0)

# -----------------------------
# Entry Point
# -----------------------------
if __name__ == "__main__":
    main()