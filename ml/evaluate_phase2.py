"""Evaluation and baseline-vs-experimental comparison for Phase 2 MobileNetV2."""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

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

from ml.config import BASE_DIR, DEFAULT_BATCH_SIZE, DEFAULT_METRICS_PATH, IMAGE_SIZE
from ml.dataset_prep_phase2 import PHASE2_PROCESSED_DEFAULT

PHASE2_MODELS_DIR = BASE_DIR / "backend" / "models" / "experiments" / "phase2_mobilenetv2"
PHASE2_MODEL_PATH = PHASE2_MODELS_DIR / "agrovision_mobilenetv2_phase2.keras"
PHASE2_CLASS_INDICES_PATH = PHASE2_MODELS_DIR / "class_indices.json"
PHASE2_METRICS_PATH = PHASE2_MODELS_DIR / "evaluation_metrics.json"
PHASE2_CM_PATH = PHASE2_MODELS_DIR / "confusion_matrix.png"
PHASE2_COMPARISON_PATH = PHASE2_MODELS_DIR / "baseline_vs_phase2_comparison.json"


def evaluate_phase2_model(
    model_path: Path = PHASE2_MODEL_PATH,
    data_dir: Path = PHASE2_PROCESSED_DEFAULT / "test",
    class_indices_path: Path = PHASE2_CLASS_INDICES_PATH,
    metrics_output_path: Path = PHASE2_METRICS_PATH,
    confusion_matrix_path: Path = PHASE2_CM_PATH,
    baseline_metrics_path: Path = DEFAULT_METRICS_PATH,
    comparison_output_path: Path = PHASE2_COMPARISON_PATH,
    batch_size: int = DEFAULT_BATCH_SIZE,
) -> Dict[str, object]:
    """Evaluate Phase 2 model on its independent held-out test set and compare to baseline."""
    if not model_path.exists():
        raise FileNotFoundError(f"Experimental Phase 2 model not found at '{model_path}'.")
    if not data_dir.exists():
        raise FileNotFoundError(f"Evaluation directory not found at '{data_dir}'.")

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
        title="AgroVision AI Phase 2 MobileNetV2 Confusion Matrix",
        ylabel="True Label",
        xlabel="Predicted Label",
    )
    plt.setp(ax.get_xticklabels(), rotation=45, ha="right", rotation_mode="anchor", fontsize=8)
    plt.setp(ax.get_yticklabels(), fontsize=8)
    fig.tight_layout()
    fig.savefig(confusion_matrix_path, dpi=150)
    plt.close(fig)

    metrics_payload: Dict[str, object] = {
        "experiment_id": "phase2_mobilenetv2",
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

    # Compare against preserved baseline if present
    if baseline_metrics_path.exists():
        base = json.loads(baseline_metrics_path.read_text(encoding="utf-8"))
        focus_classes = [
            "Tomato___Early_blight",
            "Tomato___Septoria_leaf_spot",
            "Tomato___Leaf_Mold",
            "Tomato___Target_Spot",
            "Tomato___Late_blight",
            "Corn_(maize)___Cercospora_leaf_spot Gray_leaf_spot",
        ]
        focus_comparison = {}
        for cls in focus_classes:
            b_cls = base.get("per_class_report", {}).get(cls)
            p_cls = report.get(cls)
            if isinstance(b_cls, dict) and isinstance(p_cls, dict):
                focus_comparison[cls] = {
                    "baseline_f1": round(float(b_cls["f1-score"]), 4),
                    "phase2_f1": round(float(p_cls["f1-score"]), 4),
                    "delta_f1": round(float(p_cls["f1-score"]) - float(b_cls["f1-score"]), 4),
                    "baseline_recall": round(float(b_cls["recall"]), 4),
                    "phase2_recall": round(float(p_cls["recall"]), 4),
                }

        comparison = {
            "baseline": {
                "num_samples": base.get("num_samples"),
                "accuracy": base.get("accuracy"),
                "precision_macro": base.get("precision_macro"),
                "recall_macro": base.get("recall_macro"),
                "f1_macro": base.get("f1_macro"),
            },
            "phase2": {
                "num_samples": metrics_payload["num_samples"],
                "accuracy": metrics_payload["accuracy"],
                "precision_macro": metrics_payload["precision_macro"],
                "recall_macro": metrics_payload["recall_macro"],
                "f1_macro": metrics_payload["f1_macro"],
            },
            "deltas": {
                "accuracy_delta": round(acc - float(base.get("accuracy", 0.0)), 4),
                "precision_macro_delta": round(prec_macro - float(base.get("precision_macro", 0.0)), 4),
                "recall_macro_delta": round(rec_macro - float(base.get("recall_macro", 0.0)), 4),
                "f1_macro_delta": round(f1_macro - float(base.get("f1_macro", 0.0)), 4),
            },
            "focus_weak_classes": focus_comparison,
        }
        comparison_output_path.write_text(json.dumps(comparison, indent=2), encoding="utf-8")

    return metrics_payload


def main() -> None:
    parser = argparse.ArgumentParser(description="Evaluate Phase 2 MobileNetV2 model.")
    parser.add_argument("--model-path", type=Path, default=PHASE2_MODEL_PATH)
    parser.add_argument("--data-dir", type=Path, default=PHASE2_PROCESSED_DEFAULT / "test")
    parser.add_argument("--class-indices", type=Path, default=PHASE2_CLASS_INDICES_PATH)
    parser.add_argument("--metrics-out", type=Path, default=PHASE2_METRICS_PATH)
    parser.add_argument("--cm-out", type=Path, default=PHASE2_CM_PATH)
    parser.add_argument("--comparison-out", type=Path, default=PHASE2_COMPARISON_PATH)
    parser.add_argument("--batch-size", type=int, default=DEFAULT_BATCH_SIZE)
    args = parser.parse_args()

    res = evaluate_phase2_model(
        model_path=args.model_path,
        data_dir=args.data_dir,
        class_indices_path=args.class_indices,
        metrics_output_path=args.metrics_out,
        confusion_matrix_path=args.cm_out,
        comparison_output_path=args.comparison_out,
        batch_size=args.batch_size,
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
