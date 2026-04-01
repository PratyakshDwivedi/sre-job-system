FROM python:3.9

WORKDIR /app

# Copy ONLY api folder contents into container
COPY . /app
# Install Python dependencies
RUN pip install --no-cache-dir --default-timeout=100 -r requirements.txt -i https://pypi.org/simple
EXPOSE 8000

# Environment variables
ENV REDIS_HOST=redis
ENV REDIS_PORT=6379

# Start FastAPI
CMD ["uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8000"]