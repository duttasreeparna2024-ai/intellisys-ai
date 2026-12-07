#!/usr/bin/env bash
set -e

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
  .venv/bin/pip install -r backend/requirements.txt
fi

if [ ! -f "ml/artifacts/bottleneck_bundle.joblib" ]; then
  .venv/bin/python ml/train_all.py
fi

if [ ! -d "frontend/node_modules" ]; then
  (cd frontend && npm install)
fi

if [ ! -f "frontend/dist/index.html" ]; then
  (cd frontend && npm run build)
fi

echo "Starting unified real-time IntelliSys AI at http://127.0.0.1:8000"
.venv/bin/uvicorn backend.app.main:app --host 127.0.0.1 --port 8000
