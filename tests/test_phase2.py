"""Automated tests for Phase 2 group-aware dataset prep, optimization pipeline, and baseline preservation."""

from __future__ import annotations

import hashlib
from pathlib import Path

from PIL import Image, ImageDraw

from ml.audit_dataset import audit_splits
from ml.dataset_prep_phase2 import extract_leaf_group_id, prepare_phase2_splits
from ml.train_phase2 import train_phase2_model


def _make_sample_leaf(path: Path, bg: tuple[int, int, int], spot: tuple[int, int, int], offset: int = 0) -> None:
    img = Image.new("RGB", (224, 224), color=bg)
    draw = ImageDraw.Draw(img)
    draw.ellipse([65 + offset, 65 + offset, 145 + offset, 145 + offset], fill=spot)
    img.save(path)


def test_leaf_group_id_normalization():
    assert extract_leaf_group_id("abc___R.S_HL 8315 copy 2.jpg") == "r.s_hl 8315"
    assert extract_leaf_group_id("def___RS_NLB 3660.JPG") == "rs_nlb 3660"
    assert extract_leaf_group_id("ghi___RS_NLB 3660 copy.jpg") == "rs_nlb 3660"


def test_phase2_group_dedup_and_training_pipeline(tmp_path: Path):
    raw_dir = tmp_path / "raw"
    proc_dir = tmp_path / "processed_phase2"
    exp_dir = tmp_path / "exp_models"
    model_out = exp_dir / "agrovision_mobilenetv2_phase2.keras"
    indices_out = exp_dir / "class_indices.json"
    metrics_out = exp_dir / "evaluation_metrics.json"
    cm_out = exp_dir / "confusion_matrix.png"
    cmp_out = exp_dir / "baseline_vs_phase2_comparison.json"

    for cls_name, colors in (
        ("Tomato___Early_blight", ((115, 90, 45), (60, 35, 20))),
        ("Tomato___healthy", ((40, 145, 50), (55, 170, 65))),
    ):
        cls_dir = raw_dir / cls_name
        cls_dir.mkdir(parents=True, exist_ok=True)
        for idx in range(6):
            _make_sample_leaf(
                cls_dir / f"uuid{idx}___TAG_{idx}.jpg",
                colors[0],
                colors[1],
                offset=idx * 4,
            )
        # Add copy-suffixed variant of group 0 and an exact byte duplicate of group 1
        _make_sample_leaf(
            cls_dir / "uuid_copy___TAG_0 copy.jpg",
            (colors[0][0] + 1, colors[0][1], colors[0][2]),
            colors[1],
            offset=2,
        )
        dup_bytes = (cls_dir / "uuid1___TAG_1.jpg").read_bytes()
        (cls_dir / "uuid_exact_dup___TAG_99.jpg").write_bytes(dup_bytes)

    summary = prepare_phase2_splits(
        raw_dir=raw_dir,
        field_dir=None,
        output_dir=proc_dir,
        max_groups_per_class=10,
        one_image_per_group=True,
        clean_output=True,
    )
    assert summary["total_classes"] == 2
    assert summary["deduplication_stats"]["exact_sha256_duplicates_removed"] == 2
    assert summary["deduplication_stats"]["multi_image_groups_collapsed"] == 2

    audit = audit_splits(processed_dir=proc_dir, raw_dir=None)
    assert audit["exact_sha256_overlap"] == {"train_test": 0, "train_val": 0, "val_test": 0}
    assert audit["leaf_id_suffix_overlap"] == {"train_test": 0, "train_val": 0, "val_test": 0}

    metrics = train_phase2_model(
        data_dir=proc_dir,
        model_output_path=model_out,
        class_indices_path=indices_out,
        metrics_output_path=metrics_out,
        confusion_matrix_path=cm_out,
        comparison_output_path=cmp_out,
        batch_size=4,
        epochs_head=1,
        epochs_finetune=1,
        label_smoothing=0.05,
        unfreeze_top_layers=20,
        weights=None,
    )

    assert model_out.exists()
    assert indices_out.exists()
    assert metrics_out.exists()
    assert cm_out.exists()
    assert cmp_out.exists()
    assert metrics["training_config"]["label_smoothing"] == 0.05
    assert metrics["training_config"]["lr_schedule"] == "CosineDecay"


def test_baseline_artifacts_remain_preserved():
    expected_hashes = {
        "backend/models/agrovision_mobilenetv2.keras": "996da0840f5c1f9d",
        "backend/models/class_indices.json": "a71e535b767c6d69",
        "backend/models/evaluation_metrics.json": "6b4df282a9fc3730",
        "backend/models/confusion_matrix.png": "f0f6a0f8f80cb74e",
    }
    for rel_path, prefix in expected_hashes.items():
        path = Path(rel_path)
        assert path.exists(), f"Baseline artifact missing: {rel_path}"
        digest = hashlib.sha256(path.read_bytes()).hexdigest()[:16]
        assert digest == prefix, f"Baseline artifact modified: {rel_path}"
