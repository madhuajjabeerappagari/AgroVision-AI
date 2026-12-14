"""Phase 2 MobileNetV2 training script with label smoothing, cosine LR, and targeted class weighting."""

from __future__ import annotations

import argparse
import json
import math
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

_KERAS_CACHE = Path(__file__).resolve().parent.parent / ".keras_cache"
_KERAS_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("KERAS_HOME", str(_KERAS_CACHE))

import tensorflow as tf

from ml.config import DEFAULT_BATCH_SIZE, IMAGE_SIZE, INPUT_SHAPE, RANDOM_SEED
from ml.dataset_prep_phase2 import PHASE2_PROCESSED_DEFAULT
from ml.evaluate_phase2 import (
    PHASE2_CLASS_INDICES_PATH,
    PHASE2_CM_PATH,
    PHASE2_COMPARISON_PATH,
    PHASE2_METRICS_PATH,
    PHASE2_MODEL_PATH,
    evaluate_phase2_model,
)

WEAK_FOCUS_CLASSES = {
    "Tomato___Early_blight": 1.25,
    "Tomato___Septoria_leaf_spot": 1.25,
    "Tomato___Leaf_Mold": 1.20,
    "Tomato___Target_Spot": 1.20,
    "Tomato___Late_blight": 1.15,
    "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot": 1.25,
}


def build_phase2_mobilenetv2(
    num_classes: int,
    weights: str | None = "imagenet",
    dropout_rate: float = 0.35,
    l2_reg: float = 1e-4,
) -> tuple[tf.keras.Model, tf.keras.Model]:
    """Build MobileNetV2 with stronger augmentation and L2-regularized classifier head."""
    data_augmentation = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal_and_vertical"),
            tf.keras.layers.RandomRotation(0.20),
            tf.keras.layers.RandomZoom(0.18),
            tf.keras.layers.RandomTranslation(0.08, 0.08),
            tf.keras.layers.RandomContrast(0.20),
            tf.keras.layers.RandomBrightness(0.15),
        ],
        name="phase2_data_augmentation",
    )

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=INPUT_SHAPE,
        include_top=False,
        weights=weights,
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=INPUT_SHAPE, name="leaf_image_input")
    x = data_augmentation(inputs)
    x = tf.keras.layers.Rescaling(scale=1.0 / 127.5, offset=-1.0, name="mobilenetv2_normalize")(x)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="global_avg_pool")(x)
    x = tf.keras.layers.Dropout(dropout_rate, name="classifier_dropout")(x)
    outputs = tf.keras.layers.Dense(
        num_classes,
        activation="softmax",
        kernel_regularizer=tf.keras.regularizers.l2(l2_reg),
        name="disease_predictions",
    )(x)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="AgroVision_MobileNetV2_Phase2")
    return model, base_model


def compute_class_weights(train_dir: Path, class_names: List[str]) -> Dict[int, float]:
    """Compute balanced class weights with slight emphasis on baseline weakest tomato/corn classes."""
    counts = []
    for cls in class_names:
        cls_dir = train_dir / cls
        n = sum(1 for p in cls_dir.iterdir() if p.is_file()) if cls_dir.exists() else 1
        counts.append(max(1, n))

    total = sum(counts)
    num_classes = len(class_names)
    weights_map: Dict[int, float] = {}
    for idx, cls in enumerate(class_names):
        balanced_w = total / (num_classes * counts[idx])
        boost = WEAK_FOCUS_CLASSES.get(cls, 1.0)
        weights_map[idx] = round(balanced_w * boost, 4)
    return weights_map


def train_phase2_model(
    data_dir: Path = PHASE2_PROCESSED_DEFAULT,
    model_output_path: Path = PHASE2_MODEL_PATH,
    class_indices_path: Path = PHASE2_CLASS_INDICES_PATH,
    metrics_output_path: Path = PHASE2_METRICS_PATH,
    confusion_matrix_path: Path = PHASE2_CM_PATH,
    comparison_output_path: Path = PHASE2_COMPARISON_PATH,
    batch_size: int = DEFAULT_BATCH_SIZE,
    epochs_head: int = 8,
    epochs_finetune: int = 6,
    label_smoothing: float = 0.05,
    unfreeze_top_layers: int = 60,
    weights: str | None = "imagenet",
) -> Dict[str, object]:
    """Train Phase 2 MobileNetV2 with label smoothing, cosine LR, and BN-frozen fine-tuning."""
    train_dir = data_dir / "train"
    val_dir = data_dir / "val"
    test_dir = data_dir / "test"

    if not train_dir.exists() or not val_dir.exists():
        raise FileNotFoundError(
            f"Phase 2 prepared data not found in '{data_dir}'. Run `python -m ml.dataset_prep_phase2` first."
        )

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        seed=RANDOM_SEED,
        shuffle=True,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        labels="inferred",
        label_mode="categorical",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        seed=RANDOM_SEED,
        shuffle=False,
    )

    class_names: List[str] = list(train_ds.class_names)
    num_classes = len(class_names)
    if num_classes < 2:
        raise ValueError("At least 2 classes are required.")

    total_train_files = sum(
        1 for cls in class_names for p in (train_dir / cls).iterdir() if p.is_file()
    )
    steps_per_epoch = max(1, math.ceil(total_train_files / batch_size))
    class_weight = compute_class_weights(train_dir, class_names)

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=autotune)
    val_ds = val_ds.prefetch(buffer_size=autotune)

    model, base_model = build_phase2_mobilenetv2(num_classes=num_classes, weights=weights)

    model_output_path.parent.mkdir(parents=True, exist_ok=True)
    class_indices_path.parent.mkdir(parents=True, exist_ok=True)

    loss_fn = tf.keras.losses.CategoricalCrossentropy(label_smoothing=label_smoothing)

    # Stage 1: Frozen base with CosineDecay LR
    head_schedule = tf.keras.optimizers.schedules.CosineDecay(
        initial_learning_rate=1e-3,
        decay_steps=max(1, epochs_head * steps_per_epoch),
        alpha=0.1,
    )
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=head_schedule),
        loss=loss_fn,
        metrics=["accuracy"],
    )
    head_callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(model_output_path),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=3,
            restore_best_weights=True,
        ),
    ]
    history_head = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs_head,
        class_weight=class_weight,
        callbacks=head_callbacks,
    )

    # Stage 2: Fine-tune top N layers while keeping BatchNormalization frozen
    history_ft = None
    if epochs_finetune > 0:
        base_model.trainable = True
        fine_tune_at = max(0, len(base_model.layers) - unfreeze_top_layers)
        for idx, layer in enumerate(base_model.layers):
            if idx < fine_tune_at or isinstance(layer, tf.keras.layers.BatchNormalization):
                layer.trainable = False
            else:
                layer.trainable = True

        ft_schedule = tf.keras.optimizers.schedules.CosineDecay(
            initial_learning_rate=5e-5,
            decay_steps=max(1, epochs_finetune * steps_per_epoch),
            alpha=0.05,
        )
        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=ft_schedule),
            loss=loss_fn,
            metrics=["accuracy"],
        )
        ft_callbacks = [
            tf.keras.callbacks.ModelCheckpoint(
                filepath=str(model_output_path),
                monitor="val_accuracy",
                save_best_only=True,
                verbose=1,
            ),
            tf.keras.callbacks.EarlyStopping(
                monitor="val_loss",
                patience=3,
                restore_best_weights=True,
            ),
        ]
        history_ft = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_finetune,
            class_weight=class_weight,
            callbacks=ft_callbacks,
        )

    # Reload best checkpoint if saved by ModelCheckpoint, else save current weights
    if not model_output_path.exists():
        model.save(model_output_path)

    class_metadata = {
        "experiment_id": "phase2_mobilenetv2",
        "classes": class_names,
        "num_classes": num_classes,
        "image_size": list(IMAGE_SIZE),
        "architecture": "MobileNetV2 (Phase 2 Optimized)",
        "label_smoothing": label_smoothing,
        "unfreeze_top_layers": unfreeze_top_layers,
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    class_indices_path.write_text(json.dumps(class_metadata, indent=2), encoding="utf-8")

    eval_split = test_dir if test_dir.exists() and any(test_dir.iterdir()) else val_dir
    eval_metrics = evaluate_phase2_model(
        model_path=model_output_path,
        data_dir=eval_split,
        class_indices_path=class_indices_path,
        metrics_output_path=metrics_output_path,
        confusion_matrix_path=confusion_matrix_path,
        comparison_output_path=comparison_output_path,
        batch_size=batch_size,
    )

    eval_metrics["training_config"] = {
        "batch_size": batch_size,
        "epochs_head": epochs_head,
        "epochs_finetune": epochs_finetune,
        "label_smoothing": label_smoothing,
        "lr_schedule": "CosineDecay",
        "unfreeze_top_layers": unfreeze_top_layers,
        "bn_frozen_during_finetune": True,
        "weak_class_boosts": WEAK_FOCUS_CLASSES,
    }
    eval_metrics["training_history"] = {
        "head": {k: [float(v) for v in vals] for k, vals in history_head.history.items()},
        "finetune": (
            {k: [float(v) for v in vals] for k, vals in history_ft.history.items()}
            if history_ft is not None
            else {}
        ),
    }
    metrics_output_path.write_text(json.dumps(eval_metrics, indent=2), encoding="utf-8")
    return eval_metrics


def main() -> None:
    parser = argparse.ArgumentParser(description="Train Phase 2 experimental MobileNetV2.")
    parser.add_argument("--data-dir", type=Path, default=PHASE2_PROCESSED_DEFAULT)
    parser.add_argument("--model-out", type=Path, default=PHASE2_MODEL_PATH)
    parser.add_argument("--class-indices-out", type=Path, default=PHASE2_CLASS_INDICES_PATH)
    parser.add_argument("--metrics-out", type=Path, default=PHASE2_METRICS_PATH)
    parser.add_argument("--cm-out", type=Path, default=PHASE2_CM_PATH)
    parser.add_argument("--comparison-out", type=Path, default=PHASE2_COMPARISON_PATH)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--epochs-head", type=int, default=8)
    parser.add_argument("--epochs-finetune", type=int, default=6)
    parser.add_argument("--label-smoothing", type=float, default=0.05)
    parser.add_argument("--unfreeze-top-layers", type=int, default=60)
    parser.add_argument("--no-imagenet", action="store_true")
    args = parser.parse_args()

    weights = None if args.no_imagenet else "imagenet"
    res = train_phase2_model(
        data_dir=args.data_dir,
        model_output_path=args.model_out,
        class_indices_path=args.class_indices_out,
        metrics_output_path=args.metrics_out,
        confusion_matrix_path=args.cm_out,
        comparison_output_path=args.comparison_out,
        batch_size=args.batch_size,
        epochs_head=args.epochs_head,
        epochs_finetune=args.epochs_finetune,
        label_smoothing=args.label_smoothing,
        unfreeze_top_layers=args.unfreeze_top_layers,
        weights=weights,
    )
    print(
        json.dumps(
            {
                "accuracy": res["accuracy"],
                "precision_macro": res["precision_macro"],
                "recall_macro": res["recall_macro"],
                "f1_macro": res["f1_macro"],
                "num_samples": res["num_samples"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
