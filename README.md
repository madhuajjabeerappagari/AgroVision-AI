# AgroVision AI — Smart Plant Disease Detection and Agricultural Advisory System

AgroVision AI is a full-stack, responsive, AI-powered agricultural technology platform built with **React.js + Tailwind CSS**, **FastAPI**, **TensorFlow / Keras (MobileNetV2)**, **OpenCV**, **Grad-CAM**, and **SQLite / MySQL**.

## Key Features
- **Deep Learning Leaf Disease Classification**: Transfer learning with **MobileNetV2** (`224×224` input, normalization, data augmentation, train/val/test evaluation).
- **Explainable AI (Grad-CAM)**: Highlights symptomatic leaf regions using TensorFlow `GradientTape` + OpenCV heatmaps.
- **Top-3 Predictions & Visual Severity**: Shows top 3 candidate diagnoses and estimates Low / Medium / High visual severity with transparent limitations.
- **Verified Treatment & Label Safety**: Prioritizes non-chemical, organic, and biological practices; clearly marks unverified commercial product names, dosages, PHI, and REI as unavailable rather than fabricating data.
- **Disease Encyclopedia**: Searchable library covering pathogen taxonomy, early/advanced symptoms, transmission, conditions, and management.
- **Smart Advisory Suite**: Grounded AI Agricultural Assistant, Weather-Based Disease Alerts, and Environmental Crop Recommendation.
- **Multilingual & Accessibility**: English, Telugu (`తెలుగు`), and Hindi (`हिन्दी`) UI + Web Speech API Read Aloud.
- **Offline-Friendly & PDF Reports**: Service worker caching + downloadable ReportLab diagnostic PDF reports.
- **User & Admin Dashboards**: Crop-wise Recharts analytics, scan history, model evaluation metrics, and full Admin CRUD/review console.

## Project Structure
```
├── backend/
│   ├── app/
│   │   ├── main.py              # FastAPI entrypoint
│   │   ├── config.py            # SQLite / MySQL & ML path settings
│   │   ├── database.py          # SQLAlchemy engine & session
│   │   ├── models.py            # ORM models
│   │   ├── schemas.py           # Pydantic schemas
│   │   ├── seed_data.py         # Curated PlantVillage agronomy & safety seed data
│   │   ├── routers/             # health, detect, diseases, treatments, dashboard, admin, advisory
│   │   └── services/            # image validation, MobileNetV2 predictor, PDF, assistant, advisory
│   └── models/                  # Trained .keras model & evaluation artifacts
├── ml/
│   ├── config.py                # 38 PlantVillage classes & hyperparameters
│   ├── dataset_prep.py          # Validation & train/val/test splitter
│   ├── train.py                 # MobileNetV2 transfer learning & fine-tuning
│   ├── evaluate.py              # Accuracy, Precision, Recall, F1, Confusion Matrix
│   └── gradcam.py               # Grad-CAM & OpenCV visual severity
├── frontend/                    # React + Vite + Tailwind CSS SPA + PWA Service Worker
├── database/schema.sql          # Portable SQLite / MySQL schema
├── docs/                        # Architecture, API, Dataset Prep, Test Cases
├── tests/                       # Pytest backend & ML pipeline suites
└── requirements.txt
```

## Installation & Setup

### 1. Python Backend & ML Environment
```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
```
Copy `.env.example` to `.env` if you want to customize settings or switch from SQLite to MySQL (`DATABASE_URL=mysql+pymysql://user:pass@localhost:3306/agrovision_db`).

### 2. Frontend Setup
```powershell
cd frontend
npm.cmd install
```

### 3. Prepare Dataset & Train MobileNetV2 Model
Follow [docs/DATASET_PREPARATION.md](docs/DATASET_PREPARATION.md) to place PlantVillage images in `data/raw/PlantVillage`, then run:
```powershell
.\.venv\Scripts\python.exe -m ml.dataset_prep --clean
.\.venv\Scripts\python.exe -m ml.train --epochs-head 10 --epochs-finetune 10
```
> **Note**: If the model has not been trained yet, AgroVision AI does **not** fake predictions—the `/api/predict` endpoint and UI clearly display model setup instructions.

## Running the Application

Start the FastAPI backend:
```powershell
.\.venv\Scripts\python.exe -m uvicorn backend.app.main:app --host 127.0.0.1 --port 8000 --reload
```

In a second terminal, start the React frontend:
```powershell
cd frontend
npm.cmd run dev
```
Open `http://localhost:5173` in your browser (API docs at `http://127.0.0.1:8000/docs`).

## Running Tests
```powershell
.\.venv\Scripts\python.exe -m pytest -v tests/
cd frontend
npm.cmd run build
```
