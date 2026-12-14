"""MobileNetV2 transfer learning training script for AgroVision AI (PlantVillage + field images)."""

from __future__ import annotations

import argparse
import json
import os
from datetime import datetime, timezone
from pathlib import Path
from typing import Dict, List

_KERAS_CACHE = Path(__file__).resolve().parent.parent / ".keras_cache"
_KERAS_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("KERAS_HOME", str(_KERAS_CACHE))

import tensorflow as tf

from ml.config import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_CLASS_INDICES_PATH,
    DEFAULT_CONFUSION_MATRIX_PATH,
    DEFAULT_EPOCHS_FINETUNE,
    DEFAULT_EPOCHS_HEAD,
    DEFAULT_LEARNING_RATE_FINETUNE,
    DEFAULT_LEARNING_RATE_HEAD,
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    DEFAULT_PROCESSED_DIR,
    IMAGE_SIZE,
    INPUT_SHAPE,
    RANDOM_SEED,
)
from ml.evaluate import evaluate_model


def build_mobilenetv2_classifier(
    num_classes: int,
    weights: str | None = "imagenet",
    dropout_rate: float = 0.3,
) -> tuple[tf.keras.Model, tf.keras.Model]:
    """Build MobileNetV2 transfer learning model with augmentation and preprocessing."""
    data_augmentation = tf.keras.Sequential(
        [
            tf.keras.layers.RandomFlip("horizontal_and_vertical"),
            tf.keras.layers.RandomRotation(0.15),
            tf.keras.layers.RandomZoom(0.15),
            tf.keras.layers.RandomContrast(0.15),
        ],
        name="data_augmentation",
    )

    base_model = tf.keras.applications.MobileNetV2(
        input_shape=INPUT_SHAPE,
        include_top=False,
        weights=weights,
    )
    base_model.trainable = False

    inputs = tf.keras.Input(shape=INPUT_SHAPE, name="leaf_image_input")
    x = data_augmentation(inputs)
    # MobileNetV2 expects pixel values normalized to [-1, 1]
    x = tf.keras.layers.Rescaling(scale=1.0 / 127.5, offset=-1.0, name="mobilenetv2_normalize")(x)
    x = base_model(x, training=False)
    x = tf.keras.layers.GlobalAveragePooling2D(name="global_avg_pool")(x)
    x = tf.keras.layers.Dropout(dropout_rate, name="classifier_dropout")(x)
    outputs = tf.keras.layers.Dense(num_classes, activation="softmax", name="disease_predictions")(x)

    model = tf.keras.Model(inputs=inputs, outputs=outputs, name="AgroVision_MobileNetV2")
    return model, base_model


def train_model(
    data_dir: Path = DEFAULT_PROCESSED_DIR,
    model_output_path: Path = DEFAULT_MODEL_PATH,
    class_indices_path: Path = DEFAULT_CLASS_INDICES_PATH,
    metrics_output_path: Path = DEFAULT_METRICS_PATH,
    confusion_matrix_path: Path = DEFAULT_CONFUSION_MATRIX_PATH,
    batch_size: int = DEFAULT_BATCH_SIZE,
    epochs_head: int = DEFAULT_EPOCHS_HEAD,
    epochs_finetune: int = DEFAULT_EPOCHS_FINETUNE,
    weights: str | None = "imagenet",
) -> Dict[str, object]:
    """Train MobileNetV2 on PlantVillage train/val splits, evaluate, and save artifacts."""
    train_dir = data_dir / "train"
    val_dir = data_dir / "val"
    test_dir = data_dir / "test"

    if not train_dir.exists() or not val_dir.exists():
        raise FileNotFoundError(
            f"Prepared train/val directories not found in '{data_dir}'. "
            "Run `python -m ml.dataset_prep` first."
        )

    train_ds = tf.keras.utils.image_dataset_from_directory(
        train_dir,
        labels="inferred",
        label_mode="int",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        seed=RANDOM_SEED,
        shuffle=True,
    )
    val_ds = tf.keras.utils.image_dataset_from_directory(
        val_dir,
        labels="inferred",
        label_mode="int",
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        seed=RANDOM_SEED,
        shuffle=False,
    )

    class_names: List[str] = list(train_ds.class_names)
    num_classes = len(class_names)
    if num_classes < 2:
        raise ValueError("At least 2 disease/healthy classes are required to train a classifier.")

    autotune = tf.data.AUTOTUNE
    train_ds = train_ds.prefetch(buffer_size=autotune)
    val_ds = val_ds.prefetch(buffer_size=autotune)

    model, base_model = build_mobilenetv2_classifier(num_classes=num_classes, weights=weights)

    model_output_path.parent.mkdir(parents=True, exist_ok=True)
    class_indices_path.parent.mkdir(parents=True, exist_ok=True)

    callbacks = [
        tf.keras.callbacks.ModelCheckpoint(
            filepath=str(model_output_path),
            monitor="val_accuracy",
            save_best_only=True,
            verbose=1,
        ),
        tf.keras.callbacks.EarlyStopping(
            monitor="val_loss",
            patience=4,
            restore_best_weights=True,
        ),
        tf.keras.callbacks.ReduceLROnPlateau(
            monitor="val_loss",
            factor=0.3,
            patience=2,
            min_lr=1e-7,
        ),
    ]

    # Stage 1: Train classification head with frozen MobileNetV2 base
    model.compile(
        optimizer=tf.keras.optimizers.Adam(learning_rate=DEFAULT_LEARNING_RATE_HEAD),
        loss="sparse_categorical_crossentropy",
        metrics=["accuracy"],
    )
    history_head = model.fit(
        train_ds,
        validation_data=val_ds,
        epochs=epochs_head,
        callbacks=callbacks,
    )

    # Stage 2: Fine-tune top MobileNetV2 convolutional blocks
    history_ft = None
    if epochs_finetune > 0:
        base_model.trainable = True
        fine_tune_at = max(0, len(base_model.layers) - 40)
        for layer in base_model.layers[:fine_tune_at]:
            layer.trainable = False

        model.compile(
            optimizer=tf.keras.optimizers.Adam(learning_rate=DEFAULT_LEARNING_RATE_FINETUNE),
            loss="sparse_categorical_crossentropy",
            metrics=["accuracy"],
        )
        history_ft = model.fit(
            train_ds,
            validation_data=val_ds,
            epochs=epochs_finetune,
            callbacks=callbacks,
        )

    # Ensure final model is saved
    model.save(model_output_path)

    class_metadata = {
        "classes": class_names,
        "num_classes": num_classes,
        "image_size": list(IMAGE_SIZE),
        "architecture": "MobileNetV2",
        "trained_at": datetime.now(timezone.utc).isoformat(),
    }
    class_indices_path.write_text(json.dumps(class_metadata, indent=2), encoding="utf-8")

    eval_split = test_dir if test_dir.exists() and any(test_dir.iterdir()) else val_dir
    eval_metrics = evaluate_model(
        model_path=model_output_path,
        data_dir=eval_split,
        class_indices_path=class_indices_path,
        metrics_output_path=metrics_output_path,
        confusion_matrix_path=confusion_matrix_path,
        batch_size=batch_size,
    )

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
    parser = argparse.ArgumentParser(description="Train AgroVision AI MobileNetV2 classifier.")
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    parser.add_argument("--model-out", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--class-indices-out", type=Path, default=DEFAULT_CLASS_INDICES_PATH)
    parser.add_argument("--metrics-out", type=Path, default=DEFAULT_METRICS_PATH)
    parser.add_argument("--cm-out", type=Path, default=DEFAULT_CONFUSION_MATRIX_PATH)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    parser.add_argument("--epochs-head", type=int, default=DEFAULT_EPOCHS_HEAD)
    parser.add_argument("--epochs-finetune", type=int, default=DEFAULT_EPOCHS_FINETUNE)
    parser.add_argument("--no-imagenet", action="store_true", help="Train without downloading ImageNet weights.")
    args = parser.parse_args()

    weights = None if args.no_imagenet else "imagenet"
    metrics = train_model(
        data_dir=args.data_dir,
        model_output_path=args.model_out,
        class_indices_path=args.class_indices_out,
        metrics_output_path=args.metrics_out,
        confusion_matrix_path=args.cm_out,
        batch_size=args.batch_size,
        epochs_head=args.epochs_head,
        epochs_finetune=args.epochs_finetune,
        weights=weights,
    )
    print("Training complete. Summary metrics:")
    print(
        json.dumps(
            {
                "accuracy": metrics["accuracy"],
                "precision_macro": metrics["precision_macro"],
                "recall_macro": metrics["recall_macro"],
                "f1_macro": metrics["f1_macro"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
