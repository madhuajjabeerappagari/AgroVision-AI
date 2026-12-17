# 🌱 AgroVision AI
### Smart Plant Disease Detection and Agricultural Advisory System

[![Live Website](https://img.shields.io/badge/Live-Website-brightgreen)](https://agrovision-ai-y7rg.onrender.com)
[![Model](https://img.shields.io/badge/Model-MobileNetV2-blue)]()
[![Accuracy](https://img.shields.io/badge/Test%20Accuracy-89.69%25-success)]()

## 🌐 Live Demo

**Website:** https://agrovision-ai-y7rg.onrender.com

AgroVision AI is an AI-powered web application that detects plant leaf diseases using deep learning and provides agricultural advisory information.

## ✨ Key Features

- Plant disease detection using MobileNetV2.
- Supports 38 disease classes.
- Covers 14 crop categories.
- Top-3 prediction results.
- Grad-CAM visual explanation.
- Visual leaf severity estimation.
- Disease information and agricultural guidance.
- Prediction history and dashboard.
- English and Telugu language support.

## 🧠 Machine Learning Model

| Metric | Result |
|---|---:|
| Model | MobileNetV2 |
| Test Accuracy | 89.69% |
| Correct Predictions | 409 / 456 |
| Disease Classes | 38 |
| Crop Categories | 14 |

*Model performance is based on the project's held-out test dataset. Predictions should be verified before making crop-treatment decisions.*

## 🛠️ Technology Stack

**Frontend:** React.js, Vite, Tailwind CSS

**Backend:** Python, FastAPI

**Machine Learning:** TensorFlow, Keras, MobileNetV2

**Image Explainability:** Grad-CAM, OpenCV

**Database:** SQLite / MySQL

**Deployment:** Docker, Render

## 🏗️ Project Structure

```text
AgroVision-AI/
├── backend/
├── frontend/
├── database/
├── docs/
├── ml/
├── tests/
├── Dockerfile
├── docker-compose.yml
├── render.yaml
├── requirements.txt
└── README.md
```

## 🚀 Run Locally

### 1. Clone the repository

```bash
git clone https://github.com/madhuajjabeerappagari/AgroVision-AI.git
cd AgroVision-AI
```

### 2. Install backend dependencies

```bash
pip install -r requirements.txt
```

### 3. Install frontend dependencies

```bash
cd frontend
npm install
```

### 4. Start the application

Follow the project's backend and frontend startup instructions.

## 🧪 Testing

Run the test suite:

```bash
pytest -v
```

## 🌍 Deployment

The application is deployed on Render.

**Live URL:** https://agrovision-ai-y7rg.onrender.com

## 🔮 Future Enhancements

- Improve prediction accuracy with additional datasets.
- Add more crop and disease categories.
- Enhance multilingual agricultural support.
- Add more detailed disease prevention guidance.
- Improve mobile responsiveness.

## 👨‍💻 Author

**AgroVision AI Project**

GitHub: https://github.com/madhuajjabeerappagari/AgroVision-AI

---
## 📸 Project Screenshots

![Screenshot 1](docs/screenshots/Screenshot%202026-12-17%20213545.png)

![Screenshot 2](docs/screenshots/Screenshot%202026-12-17%20213618.png)

![Screenshot 3](docs/screenshots/Screenshot%202026-12-17%20213656.png)

![Screenshot 4](docs/screenshots/Screenshot%202026-12-17%20213725.png)

![Screenshot 5](docs/screenshots/Screenshot%202026-12-17%20213738.png)

![Screenshot 6](docs/screenshots/Screenshot%202026-12-17%20213835.png)
⭐ If you find this project useful, consider giving the repository a star.
## 🏗️ System Architecture

The following diagram illustrates the AgroVision AI workflow.

```mermaid
flowchart TD
    A[User] --> B[React + Vite Frontend]
    B --> C[FastAPI Backend]
    C --> D[Image Preprocessing]
    D --> E[MobileNetV2 Model]
    E --> F[Disease Prediction]
    E --> G[Grad-CAM Explainability]
    F --> H[Severity Analysis]
    F --> I[Database]
    G --> J[Prediction Result]
    H --> J
    I --> J
    J --> B
    B --> K[Dashboard and History]
## 📚 Project Documentation

- [Project Overview](docs/PROJECT_OVERVIEW.md)
- [System Requirements](docs/SYSTEM_REQUIREMENTS.md)
- [Testing Report](docs/TESTING_REPORT.md)
- [Model Performance](docs/MODEL_PERFORMANCE.md)

## 🌐 Live Demo

[Visit AgroVision AI](https://agrovision-ai-y7rg.onrender.com)
