FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY packages/ ./packages/
COPY services/ ./services/
COPY apps/api/ ./apps/api/
COPY workers/ ./workers/
COPY examples/ ./examples/

ENV PYTHONPATH="/app"

CMD ["python", "workers/worker.py"]
