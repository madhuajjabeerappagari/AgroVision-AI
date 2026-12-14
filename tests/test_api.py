"""Backend API integration tests for AgroVision AI."""

from __future__ import annotations

import io
from pathlib import Path

from fastapi.testclient import TestClient
from PIL import Image

from backend.app.config import settings
from backend.app.main import app
from backend.app.services.predictor import model_service


def _make_jpeg_bytes(color=(34, 139, 34)) -> bytes:
    img = Image.new("RGB", (256, 256), color=color)
    buf = io.BytesIO()
    img.save(buf, format="JPEG")
    return buf.getvalue()


def test_health_and_seeded_encyclopedia():
    with TestClient(app) as client:
        res = client.get("/api/health")
        assert res.status_code == 200
        data = res.json()
        assert data["status"] == "ok"
        assert data["database_connected"] is True
        assert data["counts"]["crops"] >= 10
        assert data["counts"]["diseases"] >= 18

        crops_res = client.get("/api/crops")
        assert crops_res.status_code == 200
        assert len(crops_res.json()) >= 10

        dis_res = client.get("/api/diseases?q=Early%20Blight")
        assert dis_res.status_code == 200
        names = [d["name"] for d in dis_res.json()]
        assert any("Early Blight" in n for n in names)

        tr_res = client.get("/api/treatments?crop=Tomato")
        assert tr_res.status_code == 200
        assert len(tr_res.json()) >= 5


def test_reject_unsupported_and_corrupted_images():
    with TestClient(app) as client:
        res_txt = client.post(
            "/api/predict",
            files={"file": ("notes.txt", b"not an image", "text/plain")},
        )
        assert res_txt.status_code == 400

        res_bad_jpg = client.post(
            "/api/predict",
            files={"file": ("broken.jpg", b"corrupted-bytes", "image/jpeg")},
        )
        assert res_bad_jpg.status_code == 400


def test_predict_returns_503_when_model_untrained(monkeypatch, tmp_path: Path):
    monkeypatch.setattr(settings, "MODEL_PATH", str(tmp_path / "missing.keras"))
    monkeypatch.setattr(settings, "CLASS_INDICES_PATH", str(tmp_path / "missing.json"))
    model_service.reset_cache()

    with TestClient(app) as client:
        res = client.post(
            "/api/predict",
            files={"file": ("leaf.jpg", _make_jpeg_bytes(), "image/jpeg")},
            data={"crop_selected": "Tomato"},
        )
        assert res.status_code == 503
        assert res.json()["detail"]["error"] == "model_unavailable"


def test_advisory_assistant_weather_and_crop_recommend():
    with TestClient(app) as client:
        chat_en = client.post(
            "/api/assistant/chat",
            json={"question": "How to manage Tomato Early Blight organically?", "language": "en"},
        )
        assert chat_en.status_code == 200
        assert "Tomato Early Blight" in chat_en.json()["answer"]

        chat_te = client.post(
            "/api/assistant/chat",
            json={"question": "Tomato Late Blight symptoms", "language": "te"},
        )
        assert chat_te.status_code == 200
        assert "పంట" in chat_te.json()["answer"]

        weather_res = client.post(
            "/api/advisory/weather-alerts",
            json={
                "crop_name": "Tomato",
                "temperature_c": 20,
                "humidity_percent": 88,
                "rainfall_mm": 15,
                "leaf_wetness_hours": 10,
            },
        )
        assert weather_res.status_code == 200
        assert weather_res.json()["overall_risk"] in ("High", "Critical")

        rec_res = client.post(
            "/api/advisory/crop-recommend",
            json={"temperature_c": 24, "humidity_percent": 65, "soil_ph": 6.4, "soil_type": "loamy"},
        )
        assert rec_res.status_code == 200
        assert len(rec_res.json()["recommendations"]) >= 5


def test_admin_crop_and_user_crud():
    with TestClient(app) as client:
        crop_payload = {
            "name": "Test Millet",
            "scientific_name": "Pennisetum glaucum",
            "category": "Cereal",
            "optimal_temp_min": 22.0,
            "optimal_temp_max": 35.0,
            "optimal_humidity_min": 40.0,
            "optimal_humidity_max": 70.0,
            "optimal_ph_min": 5.5,
            "optimal_ph_max": 7.5,
            "soil_types": "Sandy loam",
            "growing_season": "Kharif",
            "description": "Drought-tolerant cereal test crop.",
        }
        created = client.post("/api/admin/crops", json=crop_payload)
        assert created.status_code == 201
        crop_id = created.json()["id"]

        deleted = client.delete(f"/api/admin/crops/{crop_id}")
        assert deleted.status_code == 200
        assert deleted.json()["deleted"] is True
