# Build Atlasphere's frontend separately so dependency layers remain cached.
FROM node:20-slim AS frontend-builder

WORKDIR /build/app/frontend
RUN corepack enable && corepack prepare pnpm@10.14.0 --activate

COPY app/frontend/package.json app/frontend/pnpm-lock.yaml ./
RUN pnpm install --frozen-lockfile

COPY app/frontend/ ./
RUN pnpm run build


# Runtime image for the FastAPI backend and compiled frontend.
FROM python:3.11-slim

RUN apt-get update \
    && apt-get install -y --no-install-recommends curl \
    && rm -rf /var/lib/apt/lists/*

WORKDIR /app
ENV PYTHONPATH=/app:/app/app/backend \
    IS_LAMBDA=false \
    ENVIRONMENT=dev

# Cache Python dependencies independently from application source changes.
COPY app/backend/requirements.txt /tmp/backend-requirements.txt
RUN pip install --no-cache-dir -r /tmp/backend-requirements.txt

COPY app ./app
COPY --from=frontend-builder /build/app/frontend/dist/. ./app/backend/static/

EXPOSE 8000
WORKDIR /app/app/backend
CMD ["sh", "-c", "rm -f ./atlasphere_render.db && python3 -m uvicorn app.backend.main:app --host 0.0.0.0 --port ${PORT:-8000} --timeout-keep-alive 65"]
