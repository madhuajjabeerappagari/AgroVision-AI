# AgroVision AI — Sample Test Cases

| Test ID | Module | Scenario / Input | Expected Result |
| :--- | :--- | :--- | :--- |
| TC-01 | Image Validation | Upload `.txt` or corrupted `.jpg` to `POST /api/predict` | HTTP `400` with clear format/corruption error message |
| TC-02 | Honest Model Check | Call `POST /api/predict` when `.keras` weights do not exist | HTTP `503` (`model_unavailable`) with PlantVillage training setup steps; zero fake predictions |
| TC-03 | ML Training & Eval | Run `ml/dataset_prep.py` + `ml/train.py` on sample dataset | `.keras` model, `class_indices.json`, `evaluation_metrics.json`, and `confusion_matrix.png` generated |
| TC-04 | End-to-End Inference | Upload valid `256×256` leaf JPG with trained model loaded | HTTP `200`, predicted crop/disease, confidence %, top-3 predictions, Grad-CAM URL, severity level + limitations, DB record saved |
| TC-05 | PDF Report | Request `GET /api/history/{id}/pdf` | HTTP `200`, `application/pdf`, valid `%PDF` report containing diagnosis, images, treatment safety, and disclaimer |
| TC-06 | Encyclopedia Search | `GET /api/diseases?q=Early%20Blight` | Returns matching Early Blight entries with all 14+ pathology and IPM fields |
| TC-07 | Treatment Safety | Inspect `GET /api/treatments?crop=Tomato` | Non-chemical, organic, biological options shown; unverified brand names/PHI/REI explicitly state unavailable |
| TC-08 | Smart Advisory | `POST /api/assistant/chat` (EN/TE/HI), `weather-alerts`, `crop-recommend` | Grounded multilingual answers, weather outbreak risk alerts, and suitability-ranked crops |
| TC-09 | Admin CRUD | Create & delete crop via `/api/admin/crops`, review scan via `/api/admin/detections/{id}/review` | HTTP `201`/`200` and persisted database updates |
| TC-10 | Offline Mode | Toggle browser Offline in DevTools after visiting Encyclopedia | Offline banner displayed and cached encyclopedia/crops remain browsable |
