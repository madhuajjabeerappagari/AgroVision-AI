# AgroVision AI — Baseline Model Evaluation, Leakage Audit & Experiment Roadmap

> **Integrity Guarantee**: All baseline metrics below are directly measured on the `456`-image held-out test set in [evaluation_metrics.json](../backend/models/evaluation_metrics.json). Future experiments are listed strictly as **Planned / Not Yet Evaluated**—no projected or unverified test scores are claimed.

---

## 1. Existing Baseline Performance Analysis

- **Model Architecture**: MobileNetV2 (`include_top=False`, ImageNet weights) + `GlobalAveragePooling2D` + `Dropout(0.3)` + `Dense(38, softmax)`
- **Artifacts Preserved**:
  - [agrovision_mobilenetv2.keras](../backend/models/agrovision_mobilenetv2.keras)
  - [class_indices.json](../backend/models/class_indices.json)
  - [evaluation_metrics.json](../backend/models/evaluation_metrics.json)
  - [confusion_matrix.png](../backend/models/confusion_matrix.png)
- **Dataset Split**: `3,420` train (`90`/class) / `684` val (`18`/class) / `456` held-out test (`12`/class) across all `38` PlantVillage classes.

### Headline Held-Out Test Metrics (`456` images)
| Metric | Value |
| :--- | :---: |
| **Test Accuracy** | **89.69%** (`0.8969`, `409 / 456` correct) |
| **Macro Precision** | **90.67%** (`0.9067`) |
| **Weighted Precision** | **90.67%** (`0.9067`) |
| **Macro Recall** | **89.69%** (`0.8969`) |
| **Macro F1 Score** | **89.08%** (`0.8908`) |
| **Weighted F1 Score** | **89.08%** (`0.8908`) |
| **Total Misclassified Images** | **47 / 456** (`10.31%`) |
| **Perfect Classes (`F1 = 1.00`)** | **9 / 38** classes |

### Training & Fine-Tuning Convergence
- **Stage 1 (Frozen Base, 6 epochs, LR `1e-3`)**:
  - Train Accuracy: `53.54%` → `89.97%` (Loss `1.8786` → `0.3567`)
  - Val Accuracy: `77.49%` → `87.13%` (Val Loss `1.0150` → `0.4471`)
- **Stage 2 (Fine-Tuning Top 40 Layers, 2 epochs, LR `1e-5`)**:
  - Train Accuracy: `92.28%` → `92.43%` (Loss `0.2402` → `0.2129`)
  - Val Accuracy peaked at **`88.60%`** (Epoch 1/2, Val Loss `0.3431` → `0.3411`), yielding `89.69%` on the test split.

---

## 2. Weakest-Performing Classes & Misclassification Patterns

Out of `47` total misclassifications across all `38` classes, the weakest classes cluster around visually overlapping tomato necrotic leaf spots, cross-crop *Phytophthora*/*Alternaria* lesions, and elongated maize blights:

| Rank | True Class | Precision | Recall | F1 | Correct | Top Confusions (Count) |
| :---: | :--- | :---: | :---: | :---: | :---: | :--- |
| 1 | `Tomato___Early_blight` | `0.7500` | `0.2500` | **0.3750** | `3/12` | `Grape___Leaf_blight` (2), `Tomato___Leaf_Mold` (2), `Tomato___Target_Spot` (2), `Potato___Early_blight` (1), `Tomato___Bacterial_spot` (1), `Tomato___Late_blight` (1) |
| 2 | `Tomato___Septoria_leaf_spot` | `0.8333` | `0.4167` | **0.5556** | `5/12` | `Grape___Black_rot` (1), `Peach___Bacterial_spot` (1), `Tomato___Bacterial_spot` (1), `Tomato___Early_blight` (1), `Tomato___Late_blight` (1), `Tomato___Leaf_Mold` (1), `Tomato___Target_Spot` (1) |
| 3 | `Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot` | `1.0000` | `0.5000` | **0.6667** | `6/12` | `Corn_(maize)___Northern_Leaf_Blight` (6) |
| 4 | `Tomato___Leaf_Mold` | `0.6111` | `0.9167` | **0.7333** | `11/12` | `Tomato___Target_Spot` (1) *(plus 7 false positives absorbed from other classes)* |
| 5 | `Tomato___Target_Spot` | `0.6667` | `0.8333` | **0.7407** | `10/12` | `Potato___Late_blight` (1), `Tomato___Septoria_leaf_spot` (1) *(plus 5 false positives absorbed)* |
| 6 | `Potato___Late_blight` | `0.7500` | `0.7500` | **0.7500** | `9/12` | `Tomato___Late_blight` (2), `Blueberry___healthy` (1) |
| 7 | `Tomato___Late_blight` | `0.7143` | `0.8333` | **0.7692** | `10/12` | `Potato___Late_blight` (1), `Tomato___Bacterial_spot` (1) |
| 8 | `Corn_(maize)___Northern_Leaf_Blight` | `0.6667` | `1.0000` | **0.8000** | `12/12` | None missed (`0`), but `6` Gray Leaf Spot samples were predicted here |

**Root Causes Observed**:
1. **Concentric & Necrotic Spot Overlap**: `Tomato___Early_blight`, `Septoria_leaf_spot`, `Target_Spot`, and `Leaf_Mold` share small brown/yellow lesions that require more than `90` training images per class and longer fine-tuning to separate reliably.
2. **Cross-Crop Pathogen Similarity**: `Potato___Late_blight` ↔ `Tomato___Late_blight` (*Phytophthora infestans*) and `Tomato___Early_blight` → `Potato___Early_blight` (*Alternaria solani*) exhibit biologically identical lesion textures when leaf-shape cues are partially cropped or rotated.
3. **Maize Foliar Elongation Confusion**: Half (`6/12`) of `Corn Gray leaf spot` images were predicted as `Corn Northern Leaf Blight`, indicating the `2`-epoch fine-tuning stage has not yet specialized enough on narrow vein-bounded rectangular lesions vs broad cigar-shaped lesions.

---

## 3. Dataset Distribution & Leakage Audit

Audited via `python -m ml.audit_dataset` ([audit_dataset.py](../ml/audit_dataset.py)):

### Raw PlantVillage Distribution (`data/raw/PlantVillage_repo/raw/color`)
- **Total raw images**: `54,305` across `38` classes
- **Severe Raw Class Imbalance (`36.2×` ratio)**:
  - Smallest classes: `Potato___healthy` (`152`), `Apple___Cedar_apple_rust` (`275`), `Peach___healthy` (`360`), `Raspberry___healthy` (`371`), `Tomato___Tomato_mosaic_virus` (`373`)
  - Largest classes: `Orange___Haunglongbing_(Citrus_greening)` (`5,507`), `Tomato___Tomato_Yellow_Leaf_Curl_Virus` (`5,357`), `Soybean___healthy` (`5,090`)
- **Processed Baseline Split (`--max-per-class 120`)**: Balanced `90` train / `18` val / `12` test per class (`4,560` total).
- **Upstream Copy Files Detected**: `1,367` filenames in the raw GitHub repository contain `"copy"` (`Corn___healthy`: `1,141`, `Corn___Northern_Leaf_Blight`: `115`, `Corn___Gray_leaf_spot`: `67`, `Squash___Powdery_mildew`: `22`, `Cherry___healthy`: `21`, `Strawberry___Leaf_scorch`: `1`).

### Train / Val / Test Data Leakage Verification
| Check | `train` vs `test` | `train` vs `val` | `val` vs `test` |
| :--- | :---: | :---: | :---: |
| **Exact SHA-256 Hash Overlap** | **0** | **0** | **0** |
| **Original Filename Overlap** | **0** | **0** | **0** |
| **Base-Stem Overlap (ignoring `copy`)** | **0** | **0** | **0** |
| **PlantVillage Leaf-ID Suffix (`___<tag>`) Overlap** | **0** | **1** (`Corn_NLB::rs_nlb 3660`) | **0** |
| **Perceptual dHash (rotations & flips)** | **0** | — | — |

**Audit Conclusion**: There is **zero train/test data leakage** (exact, filename, leaf-ID, or rotation/flip perceptual). One grouped leaf-ID pair (`rs_nlb 3660` vs `rs_nlb 3660 copy`) appeared across `train` and `val`, underscoring why future full-dataset splits should group by PlantVillage leaf-ID / exclude `"copy"` variants before splitting.

---

## 4. Recommended Dataset Improvements & Training Optimizations

### Dataset Improvements
1. **Leak-Free Group-Aware Full Split**: Strip or group by PlantVillage leaf-ID suffix (and deduplicate `1,367` `"copy"` variants) *before* creating `75% / 15% / 10%` splits so `train`, `val`, and `test` never share copies of the same physical leaf.
2. **Scale Beyond 90 Train Images/Class with Controlled Cap**: Use up to `--max-per-class 600–1000` (or full raw data with inverse-frequency class weights) so `Tomato___Early_blight` (`1,000` raw), `Septoria` (`1,771` raw), `Target_Spot` (`1,404` raw), `Leaf_Mold` (`952` raw), and `Corn___Gray_leaf_spot` (`513` raw) receive 5×–10× more training examples.
3. **Hard-Example Field Images**: Incorporate outdoor field images (`data/raw/field_images/`) especially for tomato foliar blights and maize diseases to improve robustness beyond uniform lab backgrounds.
4. **Class-Balanced Loss / Sampling**: Apply `class_weight` (or focal loss) to protect minority classes (`Potato___healthy` with `152` raw images, `Apple___Cedar_apple_rust` with `275`) when training on unbalanced full splits.

### Training Optimizations
1. **Longer Progressive Fine-Tuning + Cosine Decay**: Increase Stage 1 to `10` epochs and Stage 2 fine-tuning (top `50–60` layers of MobileNetV2) to `10–15` epochs with `CosineDecay` learning rate schedule and `label_smoothing=0.05`.
2. **Higher Input Resolution / Backbone Comparison**: Benchmark `EfficientNetV2B0` or `MobileNetV2` at `256×256` to preserve fine pycnidia/concentric-ring texture needed to distinguish `Septoria_leaf_spot`, `Early_blight`, and `Target_Spot`.
3. **Crop-Aware Conditioning / Calibration**: Optionally test crop-filtered inference post-processing (when the user explicitly selects a crop like `Tomato` or `Potato` in the UI instead of `Auto-Detect`) and temperature scaling for calibrated confidence.

---

## 5. Comparison Report: Existing Baseline vs Future Experiments

| Experiment ID | Status | Dataset Configuration | Architecture & Training Setup | Held-Out Test Accuracy | Macro F1 | Notes / Purpose |
| :--- | :--- | :--- | :--- | :---: | :---: | :--- |
| **EXP-0 (Current Baseline)** | **Evaluated (Preserved)** | 38 classes, capped at `120`/class (`3,420` train / `684` val / `456` test), 0 train/test leaks | MobileNetV2 (`224×224`), ImageNet init, 6 epochs head (`1e-3`) + 2 epochs fine-tune (`1e-5`) | **89.69%** | **89.08%** | Fast CPU baseline; preserved in `backend/models/` |
| **EXP-1 (Clean Full-Split + Longer Fine-Tune)** | *Planned (Not Yet Evaluated)* | Group-deduplicated full PlantVillage (`copy` excluded before split), capped `600`/class + class weights | MobileNetV2 (`224×224`), 10 epochs head + 12 epochs fine-tune (top 60 layers), cosine LR + label smoothing `0.05` | *Pending evaluation* | *Pending evaluation* | Targets `Early_blight`, `Septoria`, `Corn Gray_leaf_spot` recall gaps |
| **EXP-2 (Higher-Res MobileNetV2 / EfficientNetV2B0)** | *Planned (Not Yet Evaluated)* | Same clean group-deduplicated split as EXP-1 | EfficientNetV2B0 (`256×256` or `224×224`), progressive unfreezing + focal/weighted CE | *Pending evaluation* | *Pending evaluation* | Evaluates fine lesion texture discrimination vs inference latency |
| **EXP-3 (Field-Augmented Robustness)** | *Planned (Not Yet Evaluated)* | EXP-1 + `data/raw/field_images/` + color/lighting jitter | Best backbone from EXP-1/EXP-2, tested separately on PlantVillage test & held-out field images | *Pending evaluation* | *Pending evaluation* | Measures real-world farm generalization without lab-background bias |
