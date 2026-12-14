# AgroVision AI — REST API Documentation

Base URL (local dev): `http://127.0.0.1:8000`
Interactive OpenAPI / Swagger UI: `http://127.0.0.1:8000/docs`

## Health & Model Status
- `GET /api/health` — Returns API status, database connectivity, trained model availability, and entity counts.
- `GET /api/model/status` — Returns MobileNetV2 weight availability, class count, and setup steps if untrained.
- `GET /api/model/metrics` — Returns Accuracy, macro/weighted Precision, Recall, F1 Score, Confusion Matrix, and PNG URL.
- `GET /api/model/confusion-matrix` — Serves generated confusion matrix PNG image.

## Disease Detection
- `POST /api/predict` (`multipart/form-data`: `file`, `crop_selected`, optional `user_id`)
  - Validates file extension (`.jpg`, `.jpeg`, `.png`, `.webp`), MIME type, size (`<=10MB`), and Pillow image integrity.
  - Returns `400` on unsupported/corrupted files.
  - Returns `503` (`model_unavailable`) if no trained `.keras` model exists (never returns fake predictions).
  - Returns `200` with `record` (prediction, confidence, top-3 predictions, Grad-CAM URL, severity level/score/explanation), `disease_info`, `treatment_info`, and `disclaimer`.

## Encyclopedia & Treatments
- `GET /api/crops` — List all supported crops with optimal climate/soil ranges.
- `GET /api/diseases?q=&crop=&pathogen_type=` — Search and filter diseases.
- `GET /api/diseases/{disease_id}` — Detailed disease profile.
- `GET /api/treatments?crop=&disease_label=&disease_id=` — Verified treatment recommendations with explicit label-verification notices.

## User Dashboard & PDF Export
- `GET /api/dashboard/stats` — Total scans, healthy vs infected counts, crop-wise statistics, disease distribution, recent scans.
- `GET /api/history` — List detection records.
- `GET /api/history/{record_id}` — Single record with disease & treatment details.
- `GET /api/history/{record_id}/pdf` — Downloadable ReportLab PDF report.
- `DELETE /api/history/{record_id}` — Delete a detection record.

## Smart Advisory
- `POST /api/assistant/chat` — Body: `{ "question": "...", "language": "en|te|hi", "disease_context": "..." }`.
- `POST /api/advisory/weather-alerts` — Body: `{ "crop_name": "Tomato", "temperature_c": 22, "humidity_percent": 85, "rainfall_mm": 10, "leaf_wetness_hours": 8 }`.
- `POST /api/advisory/crop-recommend` — Body: `{ "temperature_c": 24, "humidity_percent": 65, "soil_ph": 6.4, "soil_type": "loamy", "season": "Warm" }`.

## Admin Console (`/api/admin/*`)
- `GET /api/admin/stats`
- `POST /api/admin/crops`, `PUT /api/admin/crops/{id}`, `DELETE /api/admin/crops/{id}`
- `POST /api/admin/diseases`, `PUT /api/admin/diseases/{id}`, `DELETE /api/admin/diseases/{id}`
- `POST /api/admin/treatments`, `PUT /api/admin/treatments/{id}`, `DELETE /api/admin/treatments/{id}`
- `GET /api/admin/users`, `POST /api/admin/users`, `PUT /api/admin/users/{id}`, `DELETE /api/admin/users/{id}`
- `GET /api/admin/detections`, `PATCH /api/admin/detections/{id}/review`
