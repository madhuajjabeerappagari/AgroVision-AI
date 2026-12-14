"""Model evaluation script: computes Accuracy, Precision, Recall, F1, and Confusion Matrix."""

from __future__ import annotations

import argparse
import json
import os
from pathlib import Path
from typing import Dict, List

_KERAS_CACHE = Path(__file__).resolve().parent.parent / ".keras_cache"
_KERAS_CACHE.mkdir(parents=True, exist_ok=True)
os.environ.setdefault("KERAS_HOME", str(_KERAS_CACHE))

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import tensorflow as tf
from sklearn.metrics import (
    accuracy_score,
    classification_report,
    confusion_matrix,
    f1_score,
    precision_score,
    recall_score,
)

from ml.config import (
    DEFAULT_BATCH_SIZE,
    DEFAULT_CLASS_INDICES_PATH,
    DEFAULT_CONFUSION_MATRIX_PATH,
    DEFAULT_METRICS_PATH,
    DEFAULT_MODEL_PATH,
    DEFAULT_PROCESSED_DIR,
    IMAGE_SIZE,
)


def evaluate_model(
    model_path: Path = DEFAULT_MODEL_PATH,
    data_dir: Path = DEFAULT_PROCESSED_DIR / "test",
    class_indices_path: Path = DEFAULT_CLASS_INDICES_PATH,
    metrics_output_path: Path = DEFAULT_METRICS_PATH,
    confusion_matrix_path: Path = DEFAULT_CONFUSION_MATRIX_PATH,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> Dict[str, object]:
    """Evaluate a trained MobileNetV2 model on a test or validation directory."""
    if not model_path.exists():
        raise FileNotFoundError(f"Trained model not found at '{model_path}'. Run ml/train.py first.")
    if not data_dir.exists():
        raise FileNotFoundError(f"Evaluation dataset directory not found at '{data_dir}'.")

    model = tf.keras.models.load_model(model_path, compile=False)

    if class_indices_path.exists():
        class_names: List[str] = json.loads(class_indices_path.read_text(encoding="utf-8"))["classes"]
    else:
        class_names = sorted(p.name for p in data_dir.iterdir() if p.is_dir())

    eval_ds = tf.keras.utils.image_dataset_from_directory(
        data_dir,
        labels="inferred",
        label_mode="int",
        class_names=class_names,
        image_size=IMAGE_SIZE,
        batch_size=batch_size,
        shuffle=False,
    )

    y_true: List[int] = []
    y_pred: List[int] = []

    for batch_images, batch_labels in eval_ds:
        preds = model.predict(batch_images, verbose=0)
        y_true.extend(batch_labels.numpy().tolist())
        y_pred.extend(np.argmax(preds, axis=1).tolist())

    acc = float(accuracy_score(y_true, y_pred))
    prec_macro = float(precision_score(y_true, y_pred, average="macro", zero_division=0))
    rec_macro = float(recall_score(y_true, y_pred, average="macro", zero_division=0))
    f1_macro = float(f1_score(y_true, y_pred, average="macro", zero_division=0))
    prec_weighted = float(precision_score(y_true, y_pred, average="weighted", zero_division=0))
    rec_weighted = float(recall_score(y_true, y_pred, average="weighted", zero_division=0))
    f1_weighted = float(f1_score(y_true, y_pred, average="weighted", zero_division=0))

    labels_indices = list(range(len(class_names)))
    cm = confusion_matrix(y_true, y_pred, labels=labels_indices)
    report = classification_report(
        y_true,
        y_pred,
        labels=labels_indices,
        target_names=class_names,
        output_dict=True,
        zero_division=0,
    )

    # Save confusion matrix figure
    confusion_matrix_path.parent.mkdir(parents=True, exist_ok=True)
    fig_size = max(8, min(22, int(len(class_names) * 0.55)))
    fig, ax = plt.subplots(figsize=(fig_size, fig_size))
    im = ax.imshow(cm, interpolation="nearest", cmap=plt.cm.Greens)
    ax.figure.colorbar(im, ax=ax)
    ax.set(
        xticks=np.arange(len(class_names)),
        yticks=np.arange(len(class_names)),
        xticklabels=class_names,
        yticklabels=class_names,
        title="AgroVision AI MobileNetV2 Confusion Matrix",
        ylabel="True Label",
        xlabel="Predicted Label",
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    fig.tight_layout()
    fig.savefig(confusion_matrix_path, dpi=150)
    plt.close(fig)

    metrics_payload = {
        "model_path": str(model_path),
        "dataset_split": str(data_dir),
        "num_samples": len(y_true),
        "num_classes": len(class_names),
        "classes": class_names,
        "accuracy": round(acc, 4),
        "precision_macro": round(prec_macro, 4),
        "recall_macro": round(rec_macro, 4),
        "f1_macro": round(f1_macro, 4),
        "precision_weighted": round(prec_weighted, 4),
        "recall_weighted": round(rec_weighted, 4),
        "f1_weighted": round(f1_weighted, 4),
        "confusion_matrix": cm.tolist(),
        "per_class_report": report,
        "confusion_matrix_image": str(confusion_matrix_path),
    }

    metrics_output_path.parent.mkdir(parents=True, exist_ok=True)
    metrics_output_path.write_text(json.dumps(metrics_payload, indent=2), encoding="utf-8")
    return metrics_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate AgroVision AI MobileNetV2 model.")
    parser.add_argument("--model-path", type=Path, default=DEFAULT_MODEL_PATH)
    parser.add_argument("--data-dir", type=Path, default=DEFAULT_PROCESSED_DIR / "test")
    parser.add_argument("--class-indices", type=Path, default=DEFAULT_CLASS_INDICES_PATH)
    parser.add_argument("--metrics-out", type=Path, default=DEFAULT_METRICS_PATH)
    parser.add_argument("--cm-out", type=Path, default=DEFAULT_CONFUSION_MATRIX_PATH)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    args = parser.parse_args()

    metrics = evaluate_model(
        model_path=args.model_path,
        data_dir=args.data_dir,
        class_indices_path=args.class_indices,
        metrics_output_path=args.metrics_out,
        confusion_matrix_path=args.cm_out,
        batch_size=args.batch_size,
    )
    print(
        json.dumps(
            {
                "accuracy": metrics["accuracy"],
                "precision_macro": metrics["precision_macro"],
                "recall_macro": metrics["recall_macro"],
                "f1_macro": metrics["f1_macro"],
                "num_samples": metrics["num_samples"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
