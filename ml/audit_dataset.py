"""Dataset distribution, class balance, and train/val/test leakage audit utility."""

from __future__ import annotations

import argparse
import hashlib
import json
from collections import defaultdict
from pathlib import Path
from typing import Dict, List

import numpy as np
from PIL import Image

from ml.config import DEFAULT_PROCESSED_DIR, DEFAULT_RAW_DIR


def _compute_dhash64(pil_img: Image.Image) -> bytes:
    """Compute a 64-bit horizontal difference hash from a grayscale PIL image."""
    gray = np.asarray(pil_img.convert("L").resize((9, 8), Image.Resampling.BILINEAR))
    return (gray[:, 1:] > gray[:, :-1]).flatten().tobytes()


def _dhash_variants(image_path: Path) -> set[bytes]:
    """Compute 64-bit difference hash across 4 rotations and horizontal flips."""
    with Image.open(image_path) as im:
        base = im.convert("L")
        variants: set[bytes] = set()
        for angle in (0, 90, 180, 270):
            rot = base.rotate(angle, expand=True) if angle else base
            variants.add(_compute_dhash64(rot))
            variants.add(_compute_dhash64(rot.transpose(Image.Transpose.FLIP_LEFT_RIGHT)))
        return variants


def audit_splits(
    processed_dir: Path = DEFAULT_PROCESSED_DIR,
    raw_dir: Path | None = DEFAULT_RAW_DIR,
) -> Dict[str, object]:
    """Audit split counts, raw class imbalance, and exact/leaf-ID/perceptual leakage."""
    split_counts: Dict[str, int] = {}
    split_hashes: Dict[str, set[str]] = defaultdict(set)
    split_orig_names: Dict[str, set[str]] = defaultdict(set)
    split_leaf_ids: Dict[str, set[str]] = defaultdict(set)
    train_dhashes: Dict[str, set[bytes]] = defaultdict(set)

    for split in ("train", "val", "test"):
        split_dir = processed_dir / split
        if not split_dir.exists():
            raise FileNotFoundError(f"Split directory not found: {split_dir}")
        count = 0
        for file_path in split_dir.rglob("*"):
            if not file_path.is_file():
                continue
            count += 1
            cls_name = file_path.parent.name
            digest = hashlib.sha256(file_path.read_bytes()).hexdigest()
            split_hashes[split].add(digest)

            orig_name = file_path.name.split("_", 1)[1] if "_" in file_path.name else file_path.name
            split_orig_names[split].add(f"{cls_name}/{orig_name}")

            if "___" in orig_name:
                suffix = orig_name.split("___", 1)[1].rsplit(".", 1)[0].lower()
                suffix_clean = suffix.replace(" copy", "").replace("_flip", "").strip()
                split_leaf_ids[split].add(f"{cls_name}::{suffix_clean}")

            if split == "train":
                with Image.open(file_path) as im:
                    train_dhashes[cls_name].add(_compute_dhash64(im))

        split_counts[split] = count

    perceptual_train_test: List[str] = []
    for file_path in (processed_dir / "test").rglob("*"):
        if not file_path.is_file():
            continue
        cls_name = file_path.parent.name
        if _dhash_variants(file_path) & train_dhashes[cls_name]:
            perceptual_train_test.append(f"{cls_name}/{file_path.name}")

    raw_summary: Dict[str, object] = {}
    if raw_dir and raw_dir.exists():
        raw_counts = {
            d.name: sum(1 for f in d.rglob("*") if f.is_file())
            for d in sorted(raw_dir.iterdir())
            if d.is_dir()
        }
        copy_count = sum(
            1
            for d in raw_dir.iterdir()
            if d.is_dir()
            for f in d.iterdir()
            if f.is_file() and "copy" in f.name.lower()
        )
        raw_summary = {
            "total_raw_images": sum(raw_counts.values()),
            "num_classes": len(raw_counts),
            "min_class": min(raw_counts.items(), key=lambda x: x[1]) if raw_counts else None,
            "max_class": max(raw_counts.items(), key=lambda x: x[1]) if raw_counts else None,
            "copy_filename_count": copy_count,
        }

    return {
        "split_counts": split_counts,
        "exact_sha256_overlap": {
            "train_test": len(split_hashes["train"] & split_hashes["test"]),
            "train_val": len(split_hashes["train"] & split_hashes["val"]),
            "val_test": len(split_hashes["val"] & split_hashes["test"]),
        },
        "original_filename_overlap": {
            "train_test": len(split_orig_names["train"] & split_orig_names["test"]),
            "train_val": len(split_orig_names["train"] & split_orig_names["val"]),
            "val_test": len(split_orig_names["val"] & split_orig_names["test"]),
        },
        "leaf_id_suffix_overlap": {
            "train_test": len(split_leaf_ids["train"] & split_leaf_ids["test"]),
            "train_val": len(split_leaf_ids["train"] & split_leaf_ids["val"]),
            "val_test": len(split_leaf_ids["val"] & split_leaf_ids["test"]),
        },
        "perceptual_dhash_train_test_matches": len(perceptual_train_test),
        "raw_dataset_summary": raw_summary,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Audit dataset distribution and split leakage.")
    parser.add_argument("--processed-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    parser.add_argument("--raw-dir", type=Path, default=Path("data/raw/PlantVillage_repo/raw/color"))
    args = parser.parse_args()
    report = audit_splits(processed_dir=args.processed_dir, raw_dir=args.raw_dir)
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
