# AgroVision AI — System Architecture

## 1. High-Level Overview

AgroVision AI uses a decoupled three-tier architecture designed for agricultural reliability, explainability, and offline resilience:

```
┌─────────────────────────────────────────────────────────────────────────┐
│                         Frontend (React + Tailwind CSS)                 │
│  Home • Detect (Upload/Camera) • Result (Grad-CAM/PDF) • Encyclopedia   │
│  Treatments • Smart Advisory (AI Chat/Weather/Crops) • Dashboard/Admin  │
│  i18n (EN/TE/HI) • Web Speech API Voice • PWA Service Worker Cache      │
└───────────────────────────────┬─────────────────────────────────────────┘
                                │ REST JSON / Multipart FormData (/api/*)
┌───────────────────────────────▼─────────────────────────────────────────┐
│                         Backend API (FastAPI + Uvicorn)                 │
│  Image Validation (Pillow) • Inference & Grad-CAM (TensorFlow/OpenCV)   │
│  Grounded Assistant • Weather Risk Engine • PDF ReportLab Generator     │
└──────────────┬─────────────────────────────────────────┬────────────────┘
               │                                         │
┌──────────────▼──────────────────┐        ┌─────────────▼────────────────┐
│  Database (SQLAlchemy ORM)      │        │  ML Artifacts (backend/models)│
│  SQLite (default) / MySQL 8+    │        │  agrovision_mobilenetv2.keras│
│  Users, Crops, Diseases,        │        │  class_indices.json          │
│  Treatments, DetectionRecords   │        │  evaluation_metrics.json     │
└─────────────────────────────────┘        └──────────────────────────────┘
```

## 2. Machine Learning Architecture

- **Backbone**: `MobileNetV2` (`include_top=False`, ImageNet transfer learning)
- **Input Pipeline**: `224 × 224 × 3` RGB images, normalized to `[-1, 1]` via `Rescaling(1/127.5, offset=-1.0)`
- **Data Augmentation**: Random horizontal/vertical flips, random rotation (`±15%`), random zoom (`±15%`), random contrast (`±15%`)
- **Classifier Head**: `GlobalAveragePooling2D` → `Dropout(0.3)` → `Dense(num_classes, softmax)`
- **Explainable AI**: TensorFlow `GradientTape` Grad-CAM over the final MobileNetV2 convolutional layer (`Conv_1` / `out_relu`), blended onto the leaf image with OpenCV `COLORMAP_JET`.
- **Visual Severity Heuristic**: OpenCV HSV leaf segmentation + symptomatic discoloration ratio combined with Grad-CAM activation focus, always accompanied by scientific limitation notes.
