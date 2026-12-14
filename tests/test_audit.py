"""Unit test for dataset distribution and leakage audit utility."""

from __future__ import annotations

from pathlib import Path

from PIL import Image, ImageDraw

from ml.audit_dataset import audit_splits


def _draw_distinct_image(path: Path, bg: tuple[int, int, int], box: tuple[int, int, int, int], fg: tuple[int, int, int]) -> None:
    img = Image.new("RGB", (64, 64), color=bg)
    draw = ImageDraw.Draw(img)
    draw.rectangle(box, fill=fg)
    img.save(path)


def test_audit_splits_detects_clean_and_leaked_files(tmp_path: Path):
    proc = tmp_path / "processed"
    for split in ("train", "val", "test"):
        (proc / split / "Tomato___healthy").mkdir(parents=True, exist_ok=True)

    # Distinct patterned images in train, val, test -> zero leakage
    _draw_distinct_image(proc / "train" / "Tomato___healthy" / "00000_a___JR_HL 1.jpg", (10, 120, 20), (4, 8, 28, 50), (220, 40, 40))
    _draw_distinct_image(proc / "val" / "Tomato___healthy" / "00000_b___JR_HL 2.jpg", (30, 140, 40), (30, 10, 60, 35), (20, 40, 220))
    _draw_distinct_image(proc / "test" / "Tomato___healthy" / "00000_c___JR_HL 3.jpg", (60, 160, 70), (10, 35, 55, 60), (240, 220, 20))

    clean = audit_splits(processed_dir=proc, raw_dir=None)
    assert clean["exact_sha256_overlap"] == {"train_test": 0, "train_val": 0, "val_test": 0}
    assert clean["leaf_id_suffix_overlap"] == {"train_test": 0, "train_val": 0, "val_test": 0}
    assert clean["perceptual_dhash_train_test_matches"] == 0

    # Inject exact duplicate across train and test -> detected immediately
    dup_bytes = (proc / "train" / "Tomato___healthy" / "00000_a___JR_HL 1.jpg").read_bytes()
    (proc / "test" / "Tomato___healthy" / "00001_dup___JR_HL 99.jpg").write_bytes(dup_bytes)

    leaked = audit_splits(processed_dir=proc, raw_dir=None)
    assert leaked["exact_sha256_overlap"]["train_test"] == 1
    assert leaked["perceptual_dhash_train_test_matches"] == 1
