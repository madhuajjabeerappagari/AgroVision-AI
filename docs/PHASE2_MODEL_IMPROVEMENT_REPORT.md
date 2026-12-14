# AgroVision AI — Phase 2 Model Improvement Report

> **Preservation & Evaluation Integrity**: The existing baseline model ([agrovision_mobilenetv2.keras](../backend/models/agrovision_mobilenetv2.keras)), [class_indices.json](../backend/models/class_indices.json), [evaluation_metrics.json](../backend/models/evaluation_metrics.json), and [confusion_matrix.png](../backend/models/confusion_matrix.png) remain **100% preserved and unchanged**. All Phase 2 artifacts are stored separately under `backend/models/experiments/phase2_mobilenetv2/`, and all reported Phase 2 metrics are directly measured on the independent `756`-image Phase 2 held-out test set.

---

## 1. Dataset Changes & Leakage Prevention (Task 1)

### Raw PlantVillage Inspection (`data/raw/PlantVillage_repo/raw/color`)
- **Total raw images inspected**: `54,305` across `38` classes (`0` corrupted files).
- **Exact SHA-256 duplicates found & removed**: `21` exact duplicate files (e.g., identical images stored under distinct UUID prefixes in `Apple___healthy`).
- **`"copy"`-suffixed filenames**: `1,367` raw files contain `"copy"` in their filenames, concentrated heavily in `Corn_(maize)___healthy` (`1,141 / 1,162` files). Hashing proved that **all `1,162` `Corn_(maize)___healthy` files have distinct SHA-256 digests**, while `457` pairs share normalized leaf-ID suffixes (`copy` vs `copy 2`). Blindly deleting every `"copy"` file would have destroyed `Corn_(maize)___healthy`; therefore, Phase 2 uses **leaf-ID group deduplication** rather than naive string filtering.
- **Multi-image leaf-ID groups collapsed**: `627` multi-image leaf-ID groups (`774` extra variants) collapsed to **one canonical non-copy image per physical leaf ID** via [dataset_prep_phase2.py](../ml/dataset_prep_phase2.py).

### Phase 2 Dataset Splits (`data/processed_phase2/`)
- **Capping & Balance**: Capped at `200` unique leaf groups per class (`150` train / `30` val / `20` test for 37 classes; `Potato___healthy` has `152` unique raw groups → `114` train / `22` val / `16` test).
- **Split Totals**: **`5,664` train** / **`1,132` validation** / **`756` held-out test** (`7,552` total images).
- **Leakage Audit (`python -m ml.audit_dataset --processed-dir data/processed_phase2`)**:
  - Exact SHA-256 overlap (`train/val`, `train/test`, `val/test`): **`0 / 0 / 0`**
  - Original filename overlap (`train/val`, `train/test`, `val/test`): **`0 / 0 / 0`**
  - PlantVillage leaf-ID suffix overlap (`train/val`, `train/test`, `val/test`): **`0 / 0 / 0`** (eliminating the `1` `train/val` `RS_NLB 3660` overlap present in the baseline split)
  - 64-bit Perceptual dHash (rotations & flips) `train` vs `test` matches: **`0`**

---

## 2. Training Configurations & Model Optimizations (Task 2 & Task 3)

Implemented in [train_phase2.py](../ml/train_phase2.py) and saved to `backend/models/experiments/phase2_mobilenetv2/`:

| Hyperparameter / Strategy | Baseline (`EXP-0`) | Phase 2 (`phase2_mobilenetv2`) |
| :--- | :--- | :--- |
| **Dataset Split** | `3,420` train / `684` val / `456` test | **`5,664` train / `1,132` val / `756` test** (group-deduplicated) |
| **Data Augmentation** | Flip, Rotation(0.15), Zoom(0.15), Contrast(0.15) | Flip, Rotation(0.20), Zoom(0.18), Translation(0.08), Contrast(0.20), Brightness(0.15) |
| **Loss Function** | Sparse Categorical Cross-Entropy | **Categorical Cross-Entropy + `label_smoothing=0.05`** |
| **Classifier Head** | `Dropout(0.30)` + `Dense(38)` | `Dropout(0.35)` + `Dense(38, kernel_regularizer=L2(1e-4))` |
| **LR Schedule** | Fixed `1e-3` (head) + `1e-5` (FT) + `ReduceLROnPlateau` | **`CosineDecay`**: `1e-3 → 1e-4` (head), `5e-5 → 2.5e-6` (FT) |
| **Fine-Tuning Strategy** | Top `40` layers unfrozen, `2` epochs | **Top `60` layers unfrozen, `BatchNormalization` layers kept frozen**, `4` epochs |
| **Batch Size / Epochs** | `batch_size=32`, `6` head + `2` FT | `batch_size=64`, `6` head + `4` FT |
| **Class Weighting** | None | Balanced inverse-frequency + targeted focus (`1.15×–1.25×`) on baseline weak Tomato/Corn classes |

---

## 3. Experimental Results (Task 4)

Evaluated via [evaluate_phase2.py](../ml/evaluate_phase2.py) on `756` independent held-out test images ([evaluation_metrics.json](../backend/models/experiments/phase2_mobilenetv2/evaluation_metrics.json), [confusion_matrix.png](../backend/models/experiments/phase2_mobilenetv2/confusion_matrix.png)):

### Convergence Progression
- **Stage 1 (Frozen Base, 6 epochs)**: Train accuracy `51.66%` → `88.54%`; Val accuracy `78.45%` → `88.34%` (Val loss `1.2883` → `0.9051`).
- **Stage 2 (Fine-Tuning Top 60 Layers with Frozen BN, 4 epochs)**: Train accuracy `88.08%` → `95.11%`; Val accuracy climbed monotonically `89.93%` → `90.64%` → `91.96%` → **`93.02%`** (Val loss `0.8069` → `0.7077`).

---

## 4. Baseline vs Experimental Comparison

*(Note: Baseline was evaluated on its `456`-image test set; Phase 2 was evaluated on its `756`-image leak-free test set.)*

| Metric | Baseline (`EXP-0`, `n=456`) | Phase 2 (`n=756`) | Delta |
| :--- | :---: | :---: | :---: |
| **Test Accuracy** | `89.69%` (`0.8969`) | **`92.20%` (`0.9220`)** | **+2.51%** |
| **Macro Precision** | `90.67%` (`0.9067`) | **`92.29%` (`0.9229`)** | **+1.62%** |
| **Macro Recall** | `89.69%` (`0.8969`) | **`92.20%` (`0.9220`)** | **+2.51%** |
| **Macro F1 Score** | `89.08%` (`0.8908`) | **`91.97%` (`0.9197`)** | **+2.89%** |

### Weak Focus Classes Comparison ([baseline_vs_phase2_comparison.json](../backend/models/experiments/phase2_mobilenetv2/baseline_vs_phase2_comparison.json))
| Class | Baseline F1 | Phase 2 F1 | Delta F1 | Baseline Recall → Phase 2 Recall |
| :--- | :---: | :---: | :---: | :---: |
| `Tomato___Septoria_leaf_spot` | `0.5556` | **`0.8293`** | **+0.2737** | `0.4167` → **`0.8500`** |
| `Tomato___Early_blight` | `0.3750` | **`0.5625`** | **+0.1875** | `0.2500` → **`0.4500`** |
| `Tomato___Leaf_Mold` | `0.7333` | **`0.9048`** | **+0.1714** | `0.9167` → **`0.9500`** |
| `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` | `0.6667` | **`0.8000`** | **+0.1333** | `0.5000` → **`0.8000`** |
| `Tomato___Late_blight` | `0.7692` | **`0.7778`** | **+0.0085** | `0.8333` → `0.7000` |
| `Tomato___Target_Spot` | `0.7407` | `0.6829` | `-0.0578` | `0.8333` → `0.7000` |

### Remaining Misclassifications in Phase 2 (`59 / 756`)
1. `Tomato___Early_blight` (`9/20`, F1 `0.5625`): `6` predicted as `Tomato___Target_Spot`, `3` as `Tomato___Bacterial_spot`, `2` as `Tomato___Septoria_leaf_spot`.
2. `Tomato___Target_Spot` (`14/20`, F1 `0.6829`): `3` predicted as `Tomato___healthy`, `1` each as `Bacterial_spot`, `Early_blight`, `Septoria_leaf_spot`.
3. `Corn___Gray_leaf_spot` ↔ `Corn___Northern_Leaf_Blight`: symmetrical `4/20` confusions each (`F1 = 0.8000` on both).

---

## 5. Limitations & Future Improvements

1. **Unexhausted Convergence**: Stage 2 validation accuracy (`93.02%`) and validation loss (`0.7077`) were still improving cleanly at Epoch 4/4—training for `10–12` fine-tuning epochs on GPU/full dataset (`>200` samples/class) should push accuracy higher without overfitting.
2. **Tomato Concentric Spot Resolution**: Distinguishing `Tomato___Early_blight` vs `Tomato___Target_Spot` at `224×224` remains the primary bottleneck (`6/20` confusion). Testing `256×256` or `EfficientNetV2B0` + full `1,000+` images per Tomato class is recommended next.
3. **Production Deployment Decision**: Per policy, the baseline model remains active in `backend/models/` until an explicit promotion step is requested, while Phase 2 experimental weights (`agrovision_mobilenetv2_phase2.keras`) are ready for optional A/B or production promotion.
