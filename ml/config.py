"""Configuration constants for AgroVision AI ML pipeline."""

from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent.parent
DEFAULT_DATA_DIR = BASE_DIR / "data"
DEFAULT_RAW_DIR = DEFAULT_DATA_DIR / "raw" / "PlantVillage"
DEFAULT_FIELD_DIR = DEFAULT_DATA_DIR / "raw" / "field_images"
DEFAULT_PROCESSED_DIR = DEFAULT_DATA_DIR / "processed"

MODELS_DIR = BASE_DIR / "backend" / "models"
DEFAULT_MODEL_PATH = MODELS_DIR / "agrovision_mobilenetv2.keras"
DEFAULT_CLASS_INDICES_PATH = MODELS_DIR / "class_indices.json"
DEFAULT_METRICS_PATH = MODELS_DIR / "evaluation_metrics.json"
DEFAULT_CONFUSION_MATRIX_PATH = MODELS_DIR / "confusion_matrix.png"

IMAGE_SIZE = (224, 224)
INPUT_SHAPE = (224, 224, 3)
DEFAULT_BATCH_SIZE = 32
DEFAULT_EPOCHS_HEAD = 10
DEFAULT_EPOCHS_FINETUNE = 10
DEFAULT_LEARNING_RATE_HEAD = 1e-3
DEFAULT_LEARNING_RATE_FINETUNE = 1e-5
RANDOM_SEED = 42

# Standard 38 PlantVillage classes
PLANTVILLAGE_CLASSES = [
    "Apple___Apple_scab",
    "Apple___Black_rot",
    "Apple___Cedar_apple_rust",
    "Apple___healthy",
    "Blueberry___healthy",
    "Cherry_(including_sour)___Powdery_mildew",
    "Cherry_(including_sour)___healthy",
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
    "Corn_(maize)___Common_rust_",
    "Corn_(maize)___Northern_Leaf_Blight",
    "Corn_(maize)___healthy",
    "Grape___Black_rot",
    "Grape___Esca_(Black_Measles)",
    "Grape___Leaf_blight_(Isariopsis_Leaf_Spot)",
    "Grape___healthy",
    "Orange___Haunglongbing_(Citrus_greening)",
    "Peach___Bacterial_spot",
    "Peach___healthy",
    "Pepper,_bell___Bacterial_spot",
    "Pepper,_bell___healthy",
    "Potato___Early_blight",
    "Potato___Late_blight",
    "Potato___healthy",
    "Raspberry___healthy",
    "Soybean___healthy",
    "Squash___Powdery_mildew",
    "Strawberry___Leaf_scorch",
    "Strawberry___healthy",
    "Tomato___Bacterial_spot",
    "Tomato___Early_blight",
    "Tomato___Late_blight",
    "Tomato___Leaf_Mold",
    "Tomato___Septoria_leaf_spot",
    "Tomato___Spider_mites Two-spotted_spider_mite",
    "Tomato___Target_Spot",
    "Tomato___Tomato_Yellow_Leaf_Curl_Virus",
    "Tomato___Tomato_mosaic_virus",
    "Tomato___healthy",
]
