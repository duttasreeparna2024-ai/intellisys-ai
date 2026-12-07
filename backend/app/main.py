"""FastAPI Entrypoint for IntelliSys AI & CausalMind AI."""
from __future__ import annotations

import asyncio
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from backend.app.api.routes import router
from backend.app.core.config import ML_ARTIFACTS_DIR, ROOT_DIR, settings
from backend.app.core.security import hash_password
from backend.app.database.models import ModelEvaluation, ModelRegistry, User
from backend.app.database.session import Base, SessionLocal, engine
from backend.app.services.live_collector import live_collector
from backend.app.services.ml_service import ml_service
from backend.app.services.state_store import state_store

FRONTEND_DIST_DIR = ROOT_DIR / "frontend" / "dist"


def _seed_initial_db() -> None:
    db = SessionLocal()
    try:
        if not db.query(User).first():
            db.add(
                User(
                    username="capstone_admin",
                    email="admin@intellisys.local",
                    role="admin",
                    password_hash=hash_password("intellisys-demo-2026"),
                )
            )

        if not db.query(ModelRegistry).first() and ml_service.eval_report:
            rep = ml_service.eval_report
            b_models = rep.get("bottleneck", {}).get("models", {})
            for name, m in b_models.items():
                reg = ModelRegistry(
                    model_name=f"bottleneck_{name}",
                    model_version="v2.4.0",
                    task_type="bottleneck",
                    dataset_name="system_telemetry_dataset.csv",
                    feature_schema=ml_service.bottleneck_bundle["features"] if ml_service.bottleneck_bundle else [],
                    hyperparameters={"seed": rep.get("seed", 42)},
                    artifact_path=str(ML_ARTIFACTS_DIR / "bottleneck_bundle.joblib"),
                    inference_time_ms=float(m.get("inference_time_ms", 0.1)),
                    is_approved=(name in ("xgboost", "random_forest")),
                )
                db.add(reg)
                db.flush()
                db.add(
                    ModelEvaluation(
                        model_id=reg.id,
                        split_name="held_out_test_20pct",
                        metrics={k: v for k, v in m.items() if k not in ("confusion_matrix", "class_labels")},
                        confusion_matrix=m.get("confusion_matrix"),
                        class_labels=m.get("class_labels"),
                        notes="Stratified 80/20 evaluation without data leakage.",
                    )
                )

            m_models = rep.get("malware_static", {}).get("models", {})
            for name, m in m_models.items():
                reg = ModelRegistry(
                    model_name=f"malware_static_pe_{name}",
                    model_version="v2.4.0",
                    task_type="malware_static",
                    dataset_name="static_pe_malware_dataset.csv",
                    feature_schema=ml_service.malware_bundle["features"] if ml_service.malware_bundle else [],
                    hyperparameters={"seed": rep.get("seed", 42)},
                    artifact_path=str(ML_ARTIFACTS_DIR / "malware_static_bundle.joblib"),
                    inference_time_ms=float(m.get("inference_time_ms", 0.1)),
                    is_approved=True,
                )
                db.add(reg)
                db.flush()
                db.add(
                    ModelEvaluation(
                        model_id=reg.id,
                        split_name="held_out_test_20pct",
                        metrics={k: v for k, v in m.items() if k not in ("confusion_matrix", "class_labels")},
                        confusion_matrix=m.get("confusion_matrix"),
                        class_labels=m.get("class_labels"),
                        notes="Static PE feature domain only.",
                    )
                )

        db.commit()
    finally:
        db.close()


async def _live_telemetry_loop() -> None:
    """Continuously sample real host OS telemetry at 1Hz so Live Mode works out of the box."""
    while True:
        try:
            payload = await asyncio.to_thread(live_collector.collect_frame)
            state_store.ingest_live_telemetry(payload)
        except Exception:
            pass
        interval = float(state_store.settings_state.get("telemetry_interval_seconds", 1.0))
        await asyncio.sleep(max(0.5, min(5.0, interval)))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _seed_initial_db()
    # Prime an initial real-time frame immediately at boot
    try:
        initial_payload = live_collector.collect_frame()
        state_store.ingest_live_telemetry(initial_payload)
    except Exception:
        pass
    collector_task = asyncio.create_task(_live_telemetry_loop())
    try:
        yield
    finally:
        collector_task.cancel()
        try:
            await collector_task
        except asyncio.CancelledError:
            pass


app = FastAPI(
    title="IntelliSys AI — Autonomous Computer Health & CausalMind Platform",
    version=settings.APP_VERSION,
    description="Real-Time Explainable Diagnostics, Thermal Forecasting, Security Analysis, CausalMind Counterfactuals & Local Agent Bridge.",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=settings.cors_origin_list,
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(router)

# Serve built production React SPA directly when frontend/dist exists (single-origin / Docker / Railway ready)
if (FRONTEND_DIST_DIR / "index.html").exists():
    assets_dir = FRONTEND_DIST_DIR / "assets"
    if assets_dir.exists():
        app.mount("/assets", StaticFiles(directory=str(assets_dir)), name="assets")

    @app.get("/{full_path:path}", include_in_schema=False)
    def serve_spa(full_path: str):
        if full_path.startswith("api/") or full_path.startswith("ws/"):
            raise HTTPException(status_code=404, detail="Not found")
        candidate = FRONTEND_DIST_DIR / full_path
        if full_path and candidate.exists() and candidate.is_file():
            return FileResponse(str(candidate))
        return FileResponse(str(FRONTEND_DIST_DIR / "index.html"))
