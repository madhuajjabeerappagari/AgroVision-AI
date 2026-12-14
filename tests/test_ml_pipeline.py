"""End-to-end ML pipeline test: dataset split, MobileNetV2 training, evaluation, Grad-CAM, and prediction API."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image, ImageDraw

from backend.app.config import settings
from backend.app.main import app
from backend.app.services.predictor import model_service
from ml.dataset_prep import prepare_splits
from ml.train import train_model


def _create_sample_dataset(raw_dir: Path) -> None:
    classes = {
        "Tomato___healthy": (45, 145, 55),
        "Tomato___Early_blight": (120, 95, 45),
    }
    for cls_name, base_color in classes.items():
        cls_dir = raw_dir / cls_name
        cls_dir.mkdir(parents=True, exist_ok=True)
        for i in range(6):
            img = Image.new("RGB", (224, 224), color=base_color)
            draw = ImageDraw.Draw(img)
            if "Early_blight" in cls_name:
                draw.ellipse([60, 60, 140, 140], fill=(70, 40, 20), outline=(210, 185, 50), width=4)
            else:
                draw.ellipse([70, 70, 130, 130], fill=(55, 170, 65))
            img.save(cls_dir / f"sample_{i}.png")


def test_real_mobilenetv2_train_eval_gradcam_and_pdf(monkeypatch, tmp_path: Path):
    raw_dir = tmp_path / "raw"
    processed_dir = tmp_path / "processed"
    model_path = tmp_path / "models" / "agrovision_mobilenetv2.keras"
    indices_path = tmp_path / "models" / "class_indices.json"
    metrics_path = tmp_path / "models" / "evaluation_metrics.json"
    cm_path = tmp_path / "models" / "confusion_matrix.png"

    _create_sample_dataset(raw_dir)
    split_summary = prepare_splits(raw_dir=raw_dir, field_dir=None, output_dir=processed_dir)
    assert split_summary["total_classes"] == 2

    metrics = train_model(
        data_dir=processed_dir,
        model_output_path=model_path,
        class_indices_path=indices_path,
        metrics_output_path=metrics_path,
        confusion_matrix_path=cm_path,
        batch_size=4,
        epochs_head=1,
        epochs_finetune=0,
        weights=None,  # Avoid external ImageNet download during isolated unit test
    )

    assert model_path.exists()
    assert indices_path.exists()
    assert metrics_path.exists()
    assert cm_path.exists()
    assert "accuracy" in metrics and "confusion_matrix" in metrics

    monkeypatch.setattr(settings, "MODEL_PATH", str(model_path))
    monkeypatch.setattr(settings, "CLASS_INDICES_PATH", str(indices_path))
    monkeypatch.setattr(settings, "METRICS_PATH", str(metrics_path))
    monkeypatch.setattr(settings, "CONFUSION_MATRIX_PATH", str(cm_path))
    model_service.reset_cache()

    test_img = Image.new("RGB", (256, 256), color=(115, 90, 40))
    buf = io.BytesIO()
    test_img.save(buf, format="JPEG")
    buf.seek(0)

    with TestClient(app) as client:
        status_res = client.get("/api/model/status")
        assert status_res.status_code == 200
        assert status_res.json()["available"] is True

        pred_res = client.post(
            "/api/predict",
            files={"file": ("tomato_leaf.jpg", buf.getvalue(), "image/jpeg")},
            data={"crop_selected": "Tomato"},
        )
        assert pred_res.status_code == 200
        body = pred_res.json()
        record = body["record"]
        assert record["predicted_crop"] == "Tomato"
        assert len(record["top_predictions"]) == 2
        assert record["gradcam_url"].startswith("/media/gradcam/")
        assert record["severity_mask_url"].startswith("/media/gradcam/")
        assert record["severity_level"] in ("Low", "Medium", "High")
        assert "healthy_tissue_percent" in body["severity_breakdown"]
        assert "chlorosis_percent" in body["severity_breakdown"]
        assert "necrosis_percent" in body["severity_breakdown"]

        hist_res = client.get(f"/api/history?crop=Tomato&severity={record['severity_level']}")
        assert hist_res.status_code == 200
        assert any(h["id"] == record["id"] for h in hist_res.json())

        csv_res = client.get("/api/history/export/csv")
        assert csv_res.status_code == 200
        assert "text/csv" in csv_res.headers["content-type"]

        rev_res = client.patch(
            f"/api/admin/detections/{record['id']}/review",
            json={"review_status": "verified", "notes": "Confirmed lesion"},
        )
        assert rev_res.status_code == 200
        assert rev_res.json()["review_status"] == "verified"

        pdf_res = client.get(f"/api/history/{record['id']}/pdf")
        assert pdf_res.status_code == 200
        assert pdf_res.headers["content-type"] == "application/pdf"
        assert pdf_res.content[:4] == b"%PDF"

        # Clean up test record
        client.delete(f"/api/history/{record['id']}")

    model_service.reset_cache()
