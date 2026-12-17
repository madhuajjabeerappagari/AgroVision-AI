"""Shared serialization helpers for FastAPI routers."""

from __future__ import annotations

import json
from typing import Any, Dict, List

from backend.app.config import settings
from backend.app.models import DetectionRecord, Disease
from backend.app.services.confidence import assess_prediction_confidence


def serialize_disease(disease: Disease) -> Dict[str, Any]:
    """Convert a Disease ORM instance into a response dict including crop_name."""
    return {
        "id": disease.id,
        "crop_id": disease.crop_id,
        "crop_name": disease.crop.name if disease.crop else None,
        "plantvillage_label": disease.plantvillage_label,
        "name": disease.name,
        "pathogen_scientific_name": disease.pathogen_scientific_name,
        "pathogen_type": disease.pathogen_type,
        "is_healthy": disease.is_healthy,
        "description": disease.description,
        "visual_symptoms": disease.visual_symptoms,
        "early_symptoms": disease.early_symptoms,
        "advanced_symptoms": disease.advanced_symptoms,
        "causes_and_transmission": disease.causes_and_transmission,
        "favorable_conditions": disease.favorable_conditions,
        "affected_parts": disease.affected_parts,
        "severity_levels_guide": disease.severity_levels_guide,
        "organic_management": disease.organic_management,
        "cultural_management": disease.cultural_management,
        "biological_control": disease.biological_control,
        "chemical_control_info": disease.chemical_control_info,
        "prevention_tips": disease.prevention_tips,
        "favorable_temp_min": disease.favorable_temp_min,
        "favorable_temp_max": disease.favorable_temp_max,
        "favorable_humidity_min": disease.favorable_humidity_min,
        "source_reference": disease.source_reference,
        "created_at": disease.created_at,
        "updated_at": disease.updated_at,
    }


def serialize_detection(record: DetectionRecord) -> Dict[str, Any]:
    """Convert a DetectionRecord ORM object to API response dict."""
    try:
        top_preds: List[Dict[str, Any]] = json.loads(record.top_predictions_json)
    except Exception:
        top_preds = []

    mask_filename = f"mask_{record.image_filename}"
    has_mask = (settings.gradcam_dir_resolved / mask_filename).exists()
    conf_info = assess_prediction_confidence(record.confidence)

    return {
        "id": record.id,
        "user_id": record.user_id,
        "crop_selected": record.crop_selected,
        "predicted_crop": record.predicted_crop,
        "predicted_disease": record.predicted_disease,
        "plantvillage_label": record.plantvillage_label,
        "is_healthy": record.is_healthy,
        "confidence": record.confidence,
        "confidence_threshold": conf_info["confidence_threshold"],
        "is_low_confidence": conf_info["is_low_confidence"],
        "confidence_status": conf_info["confidence_status"],
        "diagnosis_status": conf_info["diagnosis_status"],
        "confidence_notice": conf_info["confidence_notice"],
        "top_predictions": top_preds,
        "severity_level": record.severity_level,
        "severity_score": record.severity_score,
        "severity_explanation": record.severity_explanation,
        "image_url": f"/media/uploads/{record.image_filename}",
        "gradcam_url": f"/media/gradcam/{record.gradcam_filename}" if record.gradcam_filename else "",
        "severity_mask_url": f"/media/gradcam/{mask_filename}" if has_mask else "",
        "model_version": record.model_version,
        "notes": record.notes,
        "review_status": record.review_status,
        "created_at": record.created_at,
    }
