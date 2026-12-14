"""Integration & regression tests for Phase 2 model, 38-class DB mapping, Grad-CAM, and baseline backup."""

from __future__ import annotations

import hashlib
import io
import json
from pathlib import Path

import numpy as np
from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend.app.config import settings
from backend.app.database import SessionLocal
from backend.app.main import app
from backend.app.models import Disease, Treatment
from backend.app.services.predictor import model_service, parse_plantvillage_label
from ml.gradcam import compute_gradcam_heatmap


def test_phase2_model_connected_and_38_classes_mapped():
    model_service.reset_cache()
    status = model_service.get_status()
    assert status["available"] is True
    assert status["num_classes"] == 38
    assert "phase2_mobilenetv2" in status["model_path"]

    classes = json.loads(settings.class_indices_path_resolved.read_text(encoding="utf-8"))["classes"]
    assert len(classes) == 38

    with TestClient(app) as client:
        assert client.get("/api/health").status_code == 200
        db = SessionLocal()
        try:
            for lbl in classes:
                crop_name, disease_name, is_healthy = parse_plantvillage_label(lbl)
                assert crop_name and disease_name
                d = db.query(Disease).filter(Disease.plantvillage_label == lbl).first()
                assert d is not None, f"Missing Disease DB row for {lbl}"
                assert d.is_healthy == is_healthy
                t = db.query(Treatment).filter(Treatment.disease_id == d.id).first()
                assert t is not None, f"Missing Treatment DB row for {lbl}"
        finally:
            db.close()


def test_phase2_gradcam_and_end_to_end_predict():
    model_service.reset_cache()
    img = Image.new("RGB", (256, 256), color=(50, 130, 50))
    draw = ImageDraw.Draw(img)
    draw.ellipse([70, 70, 165, 165], fill=(95, 65, 30), outline=(215, 195, 50), width=4)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")

    with TestClient(app) as client:
        res = client.post(
            "/api/predict",
            files={"file": ("leaf_test.jpg", buf.getvalue(), "image/jpeg")},
            data={"crop_selected": "Tomato"},
        )
        assert res.status_code == 200
        body = res.json()
        rec = body["record"]
        assert len(rec["top_predictions"]) == 3
        assert rec["gradcam_url"].startswith("/media/gradcam/")
        assert rec["severity_mask_url"].startswith("/media/gradcam/")
        assert client.get(rec["gradcam_url"]).status_code == 200
        assert client.get(rec["severity_mask_url"]).status_code == 200
        assert body["disease_info"] is not None
        assert body["treatment_info"] is not None

        # Verify direct Grad-CAM tensor output on Phase 2 model
        batch = np.expand_dims(np.array(img.resize((224, 224)), dtype=np.float32), axis=0)
        heatmap = compute_gradcam_heatmap(model_service._model, batch)
        assert heatmap.ndim == 2
        assert float(heatmap.max()) > 0.0

        # Clean up test record
        assert client.delete(f"/api/history/{rec['id']}").status_code == 200


def test_baseline_backup_folder_matches_original_hashes():
    expected = {
        "agrovision_mobilenetv2.keras": "996da0840f5c1f9d",
        "class_indices.json": "a71e535b767c6d69",
        "evaluation_metrics.json": "6b4df282a9fc3730",
        "confusion_matrix.png": "f0f6a0f8f80cb74e",
    }
    for fname, prefix in expected.items():
        orig = Path("backend/models") / fname
        backup = Path("backend/models/baseline") / fname
        assert orig.exists() and backup.exists()
        assert hashlib.sha256(orig.read_bytes()).hexdigest()[:16] == prefix
        assert hashlib.sha256(backup.read_bytes()).hexdigest()[:16] == prefix
