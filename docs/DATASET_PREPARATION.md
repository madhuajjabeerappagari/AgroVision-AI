# Dataset Preparation Instructions (PlantVillage + Field Images)

## 1. Obtain the PlantVillage Dataset
Download the PlantVillage dataset (color leaf images organized into 38 class folders such as `Tomato___Early_blight`, `Tomato___healthy`, `Potato___Late_blight`, etc.) from:
- Kaggle (`emmarex/plantdisease` or `vipoooool/new-plant-diseases-dataset`) or Mendeley / TensorFlow Datasets (`plant_village`).

Extract the class folders into:
```
data/raw/PlantVillage/
├── Apple___Apple_scab/
├── Apple___Black_rot/
├── ...
└── Tomato___healthy/
```

## 2. Optional: Add Real-World Field Images
Place field-captured photographs inside matching class folder names under:
```
data/raw/field_images/
├── Tomato___Early_blight/
└── Tomato___healthy/
```
Including real-world field images alongside PlantVillage laboratory backgrounds significantly improves generalization to outdoor lighting, soil clutter, and varying camera angles.

## 3. Generate Train / Validation / Test Splits
Run the preparation script from the project root:
```powershell
.\.venv\Scripts\python.exe -m ml.dataset_prep --raw-dir data/raw/PlantVillage --field-dir data/raw/field_images --output-dir data/processed --clean
```
This validates every image with Pillow, skips corrupted files, splits images 75% train / 15% val / 10% test, and writes `data/processed/dataset_summary.json`.

## 4. Train & Evaluate MobileNetV2
```powershell
.\.venv\Scripts\python.exe -m ml.train --data-dir data/processed --epochs-head 10 --epochs-finetune 10
```
Outputs created in `backend/models/`:
- `agrovision_mobilenetv2.keras`
- `class_indices.json`
- `evaluation_metrics.json` (Accuracy, Precision, Recall, F1, Confusion Matrix)
- `confusion_matrix.png`
