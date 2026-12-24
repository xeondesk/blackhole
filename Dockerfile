# Stage 1: Build frontend assets
FROM node:20-alpine AS frontend-builder

WORKDIR /app

COPY web/frontend/package.json web/frontend/package-lock.json* ./
RUN npm ci

COPY web/frontend/vite.config.ts web/frontend/tsconfig*.json ./
COPY web/frontend/src ./src

RUN npm run build

# Stage 2: Python backend + serve static assets
FROM python:3.12-slim

ENV IN_CONTAINER=1

# Install system deps (minimal)
RUN apk add --no-cache --virtual=.build-deps gcc libpq-dev 2>/dev/null || true

# Set workdir
WORKDIR /blackhole

# Copy only production requirements
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy backend app
COPY web/backend/app ./app

# Copy static frontend assets from build stage
COPY --from=frontend-builder /app/dist ./web/frontend/dist

# Copy repo root (data, extensions, readmeData.json, etc.)
COPY . .

# Set path so src/ is importable
ENV PYTHONPATH=/blackhole:/blackhole/src

# Default: run the FastAPI app
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
