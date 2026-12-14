# AgroVision AI — Public Internet Deployment Guide

## Active Production Model
FastAPI is configured in [config.py](../backend/app/config.py) to serve the Phase 2 optimized model:
- `MODEL_PATH=./backend/models/experiments/phase2_mobilenetv2/agrovision_mobilenetv2_phase2.keras` (`25.7 MB`)
- `CLASS_INDICES_PATH=./backend/models/experiments/phase2_mobilenetv2/class_indices.json`
- `METRICS_PATH=./backend/models/experiments/phase2_mobilenetv2/evaluation_metrics.json`
- `CONFUSION_MATRIX_PATH=./backend/models/experiments/phase2_mobilenetv2/confusion_matrix.png`
- The original baseline model remains preserved locally in `backend/models/` and `backend/models/baseline/`.

---

## Deployment Risk Checklist
1. **Container Memory (RAM)**: TensorFlow 2.22 CPU + MobileNetV2 + Grad-CAM requires ~500–700 MB RAM at inference time. Use a **>= 1–2 GB RAM** instance (e.g., Render `standard` plan) with `--workers 1` (already configured in [Dockerfile](../Dockerfile) and [render.yaml](../render.yaml)).
2. **Docker Image Size**: [Dockerfile](../Dockerfile) uses [requirements-prod.txt](../requirements-prod.txt) (`tensorflow-cpu`) rather than GPU `tensorflow` to avoid downloading ~2 GB of unused NVIDIA CUDA wheels.
3. **Database & Media Persistence**: Cloud container filesystems reset on redeploy. Always mount a persistent volume (`/var/data` in [render.yaml](../render.yaml) or volumes in [docker-compose.yml](../docker-compose.yml)), or set `DATABASE_URL=mysql+pymysql://user:pass@host:3306/agrovision_db`.
4. **HTTPS for Mobile Camera**: Mobile browsers block `navigator.mediaDevices.getUserMedia` on non-localhost HTTP domains. Render and Vercel provide HTTPS automatically.
5. **Secrets & CORS**: Keep `DATABASE_URL` credentials and optional API keys strictly in platform environment variables (never in `frontend/`). Set `CORS_ORIGINS` to your exact frontend HTTPS origin(s).

---

## Option A — Single-Service Public Deployment (Render via Docker)
Serves both the React SPA (`frontend/dist`) and FastAPI (`/api/*`, `/media/*`) under one HTTPS URL (`SERVE_FRONTEND=true`).

1. **Push repository to GitHub**:
   ```powershell
   git add .
   git commit -m "Prepare AgroVision AI Phase 2 for public deployment"
   git branch -M main
   git remote add origin https://github.com/<your-username>/<your-repo>.git
   git push -u origin main
   ```
2. **Deploy on Render**:
   - In Render Dashboard → **New + → Blueprint**, connect your GitHub repository (Render reads [render.yaml](../render.yaml)).
   - Wait for the Docker build & `/api/health` check to pass.
   - Update `CORS_ORIGINS` in Render Environment to match your assigned `https://<your-service>.onrender.com` URL.
3. **Verify Public URL**:
   - Open `https://<your-service>.onrender.com/`
   - Check `https://<your-service>.onrender.com/api/health` (`model_available: true`)
   - Upload a test leaf image on `/detect` and verify prediction, Grad-CAM, severity, and `/history`.

---

## Option B — Split Hosting (Vercel Frontend + Render/Railway Backend)

### Step 1: Deploy Backend
1. Deploy this repository as a Docker Web Service on Render or Railway using [Dockerfile](../Dockerfile).
2. Set environment variables on the backend host:
   - `SERVE_FRONTEND=false`
   - `APP_ENV=production`
   - `DEBUG=false`
   - `CORS_ORIGINS=https://<your-app>.vercel.app`
   - `DATABASE_URL=sqlite:////var/data/agrovision.db` (with persistent disk at `/var/data`) or managed MySQL URL
   - `UPLOAD_DIR=/var/data/uploads`
   - `GRADCAM_DIR=/var/data/gradcam_outputs`
3. Verify `https://<your-backend-domain>/api/health` returns HTTP `200` and `"model_available": true`.

### Step 2: Deploy Frontend (Vercel)
1. In Vercel → **Add New Project**, import your GitHub repository.
2. Set **Root Directory** to `frontend` (uses [vercel.json](../frontend/vercel.json) for SPA routing & security headers).
3. Set Environment Variable:
   - `VITE_API_BASE_URL=https://<your-backend-domain>` (no trailing slash).
4. Deploy (`npm run build` outputs `dist/`).
5. Update backend `CORS_ORIGINS` to your final Vercel URL (`https://<your-app>.vercel.app`) and verify `/detect`, `/dashboard`, and `/history` on the public Vercel URL.
