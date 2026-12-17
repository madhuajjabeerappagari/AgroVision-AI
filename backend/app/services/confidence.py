"""Confidence evaluation helper for low-confidence prediction warnings."""

from __future__ import annotations

import math
from typing import Any, Dict, Optional

from backend.app.config import settings

LOW_CONFIDENCE_MESSAGE = (
    "Low Confidence Prediction – The AI is not sufficiently confident about this result. "
    "Please upload a clearer leaf image or verify the result with an expert."
)
NORMAL_CONFIDENCE_MESSAGE = "Prediction generated – Please verify the result."


def _safe_threshold(threshold: Optional[float]) -> float:
    candidate = settings.LOW_CONFIDENCE_THRESHOLD if threshold is None else threshold
    try:
        val = float(candidate)
    except (TypeError, ValueError):
        return 50.0
    if not math.isfinite(val):
        return 50.0
    return max(0.0, min(100.0, val))


def _safe_confidence(confidence: Any) -> Optional[float]:
    if isinstance(confidence, bool) or confidence is None:
        return None
    try:
        val = float(confidence)
    except (TypeError, ValueError):
        return None
    if not math.isfinite(val) or val < 0.0 or val > 100.0:
        return None
    return round(val, 2)


def assess_prediction_confidence(
    confidence: Any,
    threshold: Optional[float] = None,
) -> Dict[str, Any]:
    """Evaluate prediction confidence against the configurable threshold safely."""
    effective_threshold = _safe_threshold(threshold)
    parsed_confidence = _safe_confidence(confidence)

    if parsed_confidence is None or parsed_confidence < effective_threshold:
        return {
            "is_valid_confidence": parsed_confidence is not None,
            "confidence": parsed_confidence,
            "confidence_threshold": effective_threshold,
            "is_low_confidence": True,
            "confidence_status": "low",
            "diagnosis_status": "unconfirmed",
            "confidence_notice": LOW_CONFIDENCE_MESSAGE,
        }

    return {
        "is_valid_confidence": True,
        "confidence": parsed_confidence,
        "confidence_threshold": effective_threshold,
        "is_low_confidence": False,
        "confidence_status": "standard",
        "diagnosis_status": "preliminary",
        "confidence_notice": NORMAL_CONFIDENCE_MESSAGE,
    }
