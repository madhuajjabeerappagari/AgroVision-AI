"""Tests for configurable low-confidence prediction warnings and safe handling."""

from __future__ import annotations

import io
import math

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.config import settings
from backend.app.main import app
from backend.app.services.confidence import (
    LOW_CONFIDENCE_MESSAGE,
    NORMAL_CONFIDENCE_MESSAGE,
    assess_prediction_confidence,
)
from backend.app.services.predictor import model_service


def _make_jpeg_bytes(color=(34, 139, 34)) -> bytes:
    img = Image.new("RGB", (256, 256), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_assess_confidence_low_threshold_and_normal():
    assert settings.LOW_CONFIDENCE_THRESHOLD == 50.0

    low = assess_prediction_confidence(49.99)
    assert low["is_valid_confidence"] is True
    assert low["confidence"] == 49.99
    assert low["confidence_threshold"] == 50.0
    assert low["is_low_confidence"] is True
    assert low["confidence_status"] == "low"
    assert low["diagnosis_status"] == "unconfirmed"
    assert low["confidence_notice"] == LOW_CONFIDENCE_MESSAGE

    boundary = assess_prediction_confidence(50.0)
    assert boundary["is_valid_confidence"] is True
    assert boundary["confidence"] == 50.0
    assert boundary["is_low_confidence"] is False
    assert boundary["confidence_status"] == "standard"
    assert boundary["diagnosis_status"] == "preliminary"
    assert boundary["confidence_notice"] == NORMAL_CONFIDENCE_MESSAGE

    high = assess_prediction_confidence(91.25)
    assert high["is_valid_confidence"] is True
    assert high["is_low_confidence"] is False
    assert high["confidence_notice"] == NORMAL_CONFIDENCE_MESSAGE


def test_assess_confidence_configurable_threshold(monkeypatch):
    monkeypatch.setattr(settings, "LOW_CONFIDENCE_THRESHOLD", 70.0)
    below_custom = assess_prediction_confidence(64.5)
    assert below_custom["confidence_threshold"] == 70.0
    assert below_custom["is_low_confidence"] is True
    assert below_custom["confidence_notice"] == LOW_CONFIDENCE_MESSAGE

    above_custom = assess_prediction_confidence(72.0)
    assert above_custom["is_low_confidence"] is False
    assert above_custom["confidence_notice"] == NORMAL_CONFIDENCE_MESSAGE

    explicit = assess_prediction_confidence(64.5, threshold=60.0)
    assert explicit["confidence_threshold"] == 60.0
    assert explicit["is_low_confidence"] is False


def test_assess_confidence_handles_missing_and_invalid_values():
    invalid_inputs = [None, True, False, "", "not-a-number", math.nan, math.inf, -5.0, 120.0]
    for bad in invalid_inputs:
        res = assess_prediction_confidence(bad)
        assert res["is_valid_confidence"] is False
        assert res["confidence"] is None
        assert res["is_low_confidence"] is True
        assert res["confidence_status"] == "low"
        assert res["diagnosis_status"] == "unconfirmed"
        assert res["confidence_notice"] == LOW_CONFIDENCE_MESSAGE


def test_predict_endpoint_low_and_normal_confidence(monkeypatch):
    def _mock_predict_with_confidence(confidence_value: float):
        return {
            "predicted_crop": "Tomato",
            "predicted_disease": "Tomato Early Blight",
            "plantvillage_label": "Tomato___Early_blight",
            "is_healthy": False,
            "confidence": confidence_value,
            "top_predictions": [
                {
                    "plantvillage_label": "Tomato___Early_blight",
                    "crop": "Tomato",
                    "disease": "Tomato Early Blight",
                    "is_healthy": False,
                    "confidence": confidence_value,
                },
                {
                    "plantvillage_label": "Tomato___Septoria_leaf_spot",
                    "crop": "Tomato",
                    "disease": "Tomato Septoria Leaf Spot",
                    "is_healthy": False,
                    "confidence": 28.1,
                },
                {
                    "plantvillage_label": "Tomato___Late_blight",
                    "crop": "Tomato",
                    "disease": "Tomato Late Blight",
                    "is_healthy": False,
                    "confidence": 14.4,
                },
            ],
            "severity_level": "Medium",
            "severity_score": 21.5,
            "severity_explanation": "Estimated lesion ratio across leaf mask.",
            "gradcam_filename": None,
            "model_version": "mobilenetv2-test",
            "severity_breakdown": {"healthy_ratio": 78.5, "lesion_ratio": 21.5},
        }

    monkeypatch.setattr(
        model_service,
        "get_status",
        lambda: {"available": True, "message": "ok", "model_version": "mobilenetv2-test"},
    )

    with TestClient(app) as client:
        monkeypatch.setattr(
            model_service,
            "predict_leaf",
            lambda _img, saved_image_name=None: _mock_predict_with_confidence(34.2),
        )
        low_res = client.post(
            "/api/predict",
            files={"file": ("leaf_low.jpg", _make_jpeg_bytes(), "image/jpeg")},
            data={"crop_selected": "Tomato"},
        )
        assert low_res.status_code == 200
        low_payload = low_res.json()
        low_record = low_payload["record"]
        assert low_record["is_low_confidence"] is True
        assert low_record["confidence_threshold"] == 50.0
        assert low_record["confidence_status"] == "low"
        assert low_record["confidence_notice"] == LOW_CONFIDENCE_MESSAGE
        assert len(low_record["top_predictions"]) == 3
        assert low_record["severity_score"] == 21.5

        low_detail = client.get(f"/api/history/{low_record['id']}")
        assert low_detail.status_code == 200
        assert low_detail.json()["record"]["is_low_confidence"] is True
        client.delete(f"/api/history/{low_record['id']}")

        monkeypatch.setattr(
            model_service,
            "predict_leaf",
            lambda _img, saved_image_name=None: _mock_predict_with_confidence(78.5),
        )
        high_res = client.post(
            "/api/predict",
            files={"file": ("leaf_high.jpg", _make_jpeg_bytes(), "image/jpeg")},
            data={"crop_selected": "Tomato"},
        )
        assert high_res.status_code == 200
        high_record = high_res.json()["record"]
        assert high_record["is_low_confidence"] is False
        assert high_record["confidence_status"] == "standard"
        assert high_record["diagnosis_status"] == "preliminary"
        assert high_record["confidence_notice"] == NORMAL_CONFIDENCE_MESSAGE
        assert len(high_record["top_predictions"]) == 3
        client.delete(f"/api/history/{high_record['id']}")
