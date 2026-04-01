FROM python:3.9

WORKDIR /app

# Copy ONLY worker code
COPY . /app
# Install only required dependency
RUN pip install --no-cache-dir redis

# Environment variables
ENV REDIS_HOST=redis
ENV REDIS_PORT=6379

# Start worker
CMD ["python", "worker.py"]