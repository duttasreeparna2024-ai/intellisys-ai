# Stage 1: Build React + TypeScript Frontend
FROM node:22-alpine AS frontend-builder
WORKDIR /app/frontend
COPY frontend/package*.json ./
RUN npm ci
COPY frontend/ ./
RUN npm run build

# Stage 2: FastAPI + ML + Built SPA Single-Container Runtime
FROM python:3.13-slim
WORKDIR /app

# libgomp1 is required by XGBoost on Debian slim
RUN apt-get update && apt-get install -y --no-install-recommends libgomp1 \
    && rm -rf /var/lib/apt/lists/*

COPY backend/requirements.txt /app/backend/requirements.txt
RUN pip install --no-cache-dir -r /app/backend/requirements.txt

COPY backend /app/backend
COPY ml /app/ml
COPY local-agent /app/local-agent
COPY research /app/research
COPY --from=frontend-builder /app/frontend/dist /app/frontend/dist

# Ensure ML artifacts match container scikit-learn/xgboost versions
RUN python ml/train_all.py

EXPOSE 8000
CMD ["sh", "-c", "uvicorn backend.app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
