"""Health, model availability, and evaluation metrics endpoints."""

from __future__ import annotations

import json

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import text
from sqlalchemy.orm import Session

from backend.app.config import settings
from backend.app.database import get_db
from backend.app.models import Crop, DetectionRecord, Disease
from backend.app.services.predictor import model_service

router = APIRouter(prefix="/api", tags=["Health & Model"])


@router.get("/health")
def health_check(db: Session = Depends(get_db)):
    """Check API, database connectivity, and trained model availability."""
    db_ok = True
    try:
        db.execute(text("SELECT 1"))
    except Exception:
        db_ok = False

    model_status = model_service.get_status()
    counts = (
        {
            "crops": db.query(Crop).count(),
            "diseases": db.query(Disease).count(),
            "detections": db.query(DetectionRecord).count(),
        }
        if db_ok
        else {"crops": 0, "diseases": 0, "detections": 0}
    )
    return {
        "status": "ok" if db_ok else "degraded",
        "database_connected": db_ok,
        "model_available": model_status["available"],
        "counts": counts,
    }


@router.get("/model/status")
def get_model_status():
    """Return trained MobileNetV2 model availability and setup instructions if missing."""
    return model_service.get_status()


@router.get("/model/metrics")
def get_model_metrics():
    """Return real evaluation metrics (Accuracy, Precision, Recall, F1, Confusion Matrix) if available."""
    metrics_path = settings.metrics_path_resolved
    if not metrics_path.exists():
        return {
            "available": False,
            "message": (
                "Evaluation metrics are unavailable because the MobileNetV2 model has not been "
                "trained and evaluated yet. Run `python -m ml.train` or `python -m ml.evaluate`."
            ),
        }

    data = json.loads(metrics_path.read_text(encoding="utf-8"))
    cm_path = settings.confusion_matrix_path_resolved
    data["available"] = True
    data["confusion_matrix_url"] = "/api/model/confusion-matrix" if cm_path.exists() else None
    return data


@router.get("/model/confusion-matrix")
def get_confusion_matrix_image():
    """Serve the generated confusion matrix PNG image."""
    cm_path = settings.confusion_matrix_path_resolved
    if not cm_path.exists():
        raise HTTPException(status_code=404, detail="Confusion matrix image not generated yet.")
    return FileResponse(cm_path, media_type="image/png")
