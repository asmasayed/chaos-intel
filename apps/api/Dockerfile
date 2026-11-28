FROM python:3.12-slim

WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y --no-install-recommends \
    curl \
    && rm -rf /var/lib/apt/lists/*

# Copy requirements and install
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy monorepo packages, services, api, and example apps
COPY packages/ ./packages/
COPY services/ ./services/
COPY apps/api/ ./apps/api/
COPY examples/ ./examples/

WORKDIR /app/apps/api

ENV PYTHONPATH="/app"
EXPOSE 8001

CMD ["python", "-m", "uvicorn", "main:app", "--host", "0.0.0.0", "--port", "8001"]
