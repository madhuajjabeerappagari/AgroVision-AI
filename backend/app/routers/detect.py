"""Plant disease prediction endpoint using TensorFlow MobileNetV2 and Grad-CAM."""

from __future__ import annotations

import json
from typing import Optional

from fastapi import APIRouter, Depends, File, Form, HTTPException, UploadFile
from sqlalchemy.orm import Session

from backend.app.database import get_db
from backend.app.models import DetectionRecord, Disease, Treatment
from backend.app.routers.helpers import serialize_detection, serialize_disease
from backend.app.services.image_validation import validate_and_save_leaf_image
from backend.app.services.predictor import model_service

router = APIRouter(prefix="/api", tags=["Detection"])


@router.post("/predict")
async def predict_plant_disease(
    file: UploadFile = File(...),
    crop_selected: str = Form(default="Auto-Detect"),
    user_id: Optional[int] = Form(default=None),
    db: Session = Depends(get_db),
):
    """Validate uploaded leaf image, run MobileNetV2 + Grad-CAM, enrich with verified advisory, and persist record."""
    saved_name, _, rgb_img = await validate_and_save_leaf_image(file)

    status = model_service.get_status()
    if not status["available"]:
        raise HTTPException(
            status_code=503,
            detail={
                "error": "model_unavailable",
                "message": status["message"],
                "setup_steps": [
                    "1. Download the PlantVillage dataset (raw class folders) into data/raw/PlantVillage",
                    "2. Prepare splits: python -m ml.dataset_prep",
                    "3. Train MobileNetV2 model: python -m ml.train",
                    "4. Refresh this page and re-run analysis.",
                ],
            },
        )

    prediction = model_service.predict_leaf(rgb_img, saved_image_name=saved_name)

    record = DetectionRecord(
        user_id=user_id,
        crop_selected=crop_selected or "Auto-Detect",
        predicted_crop=prediction["predicted_crop"],
        predicted_disease=prediction["predicted_disease"],
        plantvillage_label=prediction["plantvillage_label"],
        is_healthy=prediction["is_healthy"],
        confidence=prediction["confidence"],
        top_predictions_json=json.dumps(prediction["top_predictions"]),
        severity_level=prediction["severity_level"],
        severity_score=prediction["severity_score"],
        severity_explanation=prediction["severity_explanation"],
        image_filename=saved_name,
        gradcam_filename=prediction["gradcam_filename"],
        model_version=prediction["model_version"],
        review_status="pending",
    )
    db.add(record)
    db.commit()
    db.refresh(record)

    disease = (
        db.query(Disease)
        .filter(Disease.plantvillage_label == prediction["plantvillage_label"])
        .first()
    )
    treatment = (
        db.query(Treatment).filter(Treatment.disease_id == disease.id).first()
        if disease
        else None
    )

    return {
        "record": serialize_detection(record),
        "severity_breakdown": prediction["severity_breakdown"],
        "disease_info": serialize_disease(disease) if disease else None,
        "treatment_info": treatment,
        "disclaimer": (
            "Preliminary AI Prediction: Confirm diagnosis with an agricultural extension specialist "
            "and verify official registered product labels before applying any chemical treatments."
        ),
    }
