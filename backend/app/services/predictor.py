"""Real TensorFlow MobileNetV2 inference service with Grad-CAM and OpenCV severity analysis."""

from __future__ import annotations

import json
import os
import uuid
from pathlib import Path
from typing import Any, Dict, List, Optional, Tuple

_PROJECT_ROOT = Path(__file__).resolve().parent.parent.parent.parent
_KERAS_CACHE = _PROJECT_ROOT / ".keras_cache"
_KERAS_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("KERAS_HOME", str(_KERAS_CACHE))

import numpy as np
from PIL import Image

from backend.app.config import settings
from ml.config import IMAGE_SIZE


def parse_plantvillage_label(label: str) -> Tuple[str, str, bool]:
    """Parse a PlantVillage folder label like 'Tomato___Early_blight' into (crop, disease, is_healthy)."""
    if "___" in label:
        raw_crop, raw_disease = label.split("___", 1)
    else:
        raw_crop, raw_disease = "Unknown", label

    crop_name = (
        raw_crop.replace("_(including_sour)", "")
        .replace("_(maize)", " (Maize)")
        .replace(",_bell", " (Bell)")
        .replace("_", " ")
        .strip()
    )
    if crop_name == "Pepper (Bell)":
        crop_name = "Bell Pepper"

    is_healthy = raw_disease.lower() == "healthy"
    if is_healthy:
        disease_name = f"Healthy {crop_name} Leaf"
    else:
        disease_name = (
            raw_disease.replace("_", " ")
            .replace("  ", " ")
            .strip()
        )
    return crop_name, disease_name, is_healthy


class ModelService:
    """Singleton wrapper around the trained MobileNetV2 Keras model."""

    def __init__(self) -> None:
        self._model: Optional[Any] = None
        self._classes: List[str] = []
        self._metadata: Dict[str, Any] = {}
        self._loaded_model_mtime: Optional[float] = None

    def get_status(self) -> Dict[str, Any]:
        """Report whether a trained model and class mapping exist on disk."""
        model_path = settings.model_path_resolved
        indices_path = settings.class_indices_path_resolved
        metrics_path = settings.metrics_path_resolved

        model_exists = model_path.exists() and model_path.is_file()
        indices_exists = indices_path.exists() and indices_path.is_file()
        available = model_exists and indices_exists

        metadata: Dict[str, Any] = {}
        if indices_exists:
            try:
                metadata = json.loads(indices_path.read_text(encoding="utf-8"))
            except Exception:
                metadata = {}

        metrics_summary: Optional[Dict[str, Any]] = None
        if metrics_path.exists():
            try:
                full_metrics = json.loads(metrics_path.read_text(encoding="utf-8"))
                metrics_summary = {
                    "accuracy": full_metrics.get("accuracy"),
                    "precision_macro": full_metrics.get("precision_macro"),
                    "recall_macro": full_metrics.get("recall_macro"),
                    "f1_macro": full_metrics.get("f1_macro"),
                    "num_samples": full_metrics.get("num_samples"),
                    "num_classes": full_metrics.get("num_classes"),
                }
            except Exception:
                metrics_summary = None

        if available:
            message = (
                f"Trained MobileNetV2 model ready ({metadata.get('num_classes', len(metadata.get('classes', [])))} classes)."
            )
        else:
            message = (
                "Trained plant disease model is not installed yet. "
                "Place the PlantVillage dataset under data/raw/PlantVillage, run "
                "`python -m ml.dataset_prep`, then train the model via `python -m ml.train`."
            )

        return {
            "available": available,
            "model_path": str(model_path),
            "model_exists": model_exists,
            "class_indices_exists": indices_exists,
            "architecture": metadata.get("architecture", "MobileNetV2"),
            "num_classes": metadata.get("num_classes", 0),
            "trained_at": metadata.get("trained_at"),
            "metrics_summary": metrics_summary,
            "message": message,
        }

    def _ensure_loaded(self) -> None:
        model_path = settings.model_path_resolved
        indices_path = settings.class_indices_path_resolved

        if not model_path.exists() or not indices_path.exists():
            raise RuntimeError(
                "Trained MobileNetV2 model weights or class_indices.json not found. "
                "Please train the model using `python -m ml.train` before running predictions."
            )

        current_mtime = model_path.stat().st_mtime
        if self._model is None or self._loaded_model_mtime != current_mtime:
            import tensorflow as tf

            self._model = tf.keras.models.load_model(model_path, compile=False)
            meta = json.loads(indices_path.read_text(encoding="utf-8"))
            self._classes = list(meta["classes"])
            self._metadata = meta
            self._loaded_model_mtime = current_mtime

    def reset_cache(self) -> None:
        """Clear cached model (useful in tests or after model retraining)."""
        self._model = None
        self._classes = []
        self._metadata = {}
        self._loaded_model_mtime = None

    def predict_leaf(self, rgb_image: Image.Image, saved_image_name: str = "") -> Dict[str, Any]:
        """Run 224x224 MobileNetV2 prediction, top-3 extraction, Grad-CAM, and severity scoring."""
        self._ensure_loaded()
        assert self._model is not None

        resized = rgb_image.resize(IMAGE_SIZE, Image.Resampling.BILINEAR)
        rgb_uint8 = np.array(resized, dtype=np.uint8)
        batch = np.expand_dims(rgb_uint8.astype(np.float32), axis=0)

        probs = self._model.predict(batch, verbose=0)[0]
        probs = np.asarray(probs, dtype=np.float64)
        # Normalize safely in case logits or slight numerical drift occur
        prob_sum = float(np.sum(probs))
        if prob_sum > 0:
            probs = probs / prob_sum

        top_k = min(3, len(self._classes))
        top_indices = np.argsort(probs)[::-1][:top_k]

        top_predictions: List[Dict[str, Any]] = []
        for idx in top_indices:
            label = self._classes[int(idx)]
            crop_name, disease_name, is_healthy = parse_plantvillage_label(label)
            top_predictions.append(
                {
                    "plantvillage_label": label,
                    "crop_name": crop_name,
                    "disease_name": disease_name,
                    "is_healthy": is_healthy,
                    "confidence": round(float(probs[int(idx)]) * 100.0, 2),
                }
            )

        best_idx = int(top_indices[0])
        best = top_predictions[0]

        # Generate Grad-CAM visualization
        from ml.gradcam import (
            compute_gradcam_heatmap,
            estimate_visual_severity,
            overlay_gradcam_on_image,
            render_severity_lesion_overlay,
        )

        gradcam_filename = ""
        severity_mask_filename = ""
        heatmap = np.zeros((7, 7), dtype=np.float32)
        try:
            heatmap = compute_gradcam_heatmap(self._model, batch, class_index=best_idx)
            overlay_rgb = overlay_gradcam_on_image(rgb_uint8, heatmap)
            gradcam_filename = f"gradcam_{uuid.uuid4().hex}.jpg"
            gradcam_path = settings.gradcam_dir_resolved / gradcam_filename
            Image.fromarray(overlay_rgb).save(gradcam_path, format="JPEG", quality=92)
        except Exception:
            gradcam_filename = ""

        try:
            mask_rgb = render_severity_lesion_overlay(rgb_uint8, is_healthy=best["is_healthy"])
            severity_mask_filename = (
                f"mask_{saved_image_name}" if saved_image_name else f"mask_{uuid.uuid4().hex}.jpg"
            )
            mask_path = settings.gradcam_dir_resolved / severity_mask_filename
            Image.fromarray(mask_rgb).save(mask_path, format="JPEG", quality=92)
        except Exception:
            severity_mask_filename = ""

        severity = estimate_visual_severity(
            rgb_image=rgb_uint8,
            heatmap=heatmap,
            is_healthy=best["is_healthy"],
        )

        return {
            "predicted_crop": best["crop_name"],
            "predicted_disease": best["disease_name"],
            "plantvillage_label": best["plantvillage_label"],
            "is_healthy": best["is_healthy"],
            "confidence": best["confidence"],
            "top_predictions": top_predictions,
            "severity_level": severity["severity_level"],
            "severity_score": severity["severity_score"],
            "severity_explanation": severity["severity_explanation"],
            "severity_breakdown": severity,
            "gradcam_filename": gradcam_filename,
            "severity_mask_filename": severity_mask_filename,
            "model_version": f"{self._metadata.get('architecture', 'MobileNetV2')} ({self._metadata.get('trained_at', 'local')})",
        }


model_service = ModelService()
