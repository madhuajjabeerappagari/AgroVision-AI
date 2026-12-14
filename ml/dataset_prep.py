"""Dataset validation and train/validation/test preparation for PlantVillage + field images."""

from __future__ import annotations

import argparse
import json
import random
import shutil
from pathlib import Path
from typing import Dict, List, Tuple

from PIL import Image

from ml.config import DEFAULT_FIELD_DIR, DEFAULT_PROCESSED_DIR, DEFAULT_RAW_DIR, RANDOM_SEED

VALID_EXTENSIONS = {".jpg", ".jpeg", ".png", ".webp", ".bmp"}


def is_valid_image(file_path: Path) -> bool:
    """Verify that an image file can be opened and decoded cleanly."""
    if file_path.suffix.lower() not in VALID_EXTENSIONS:
        return False
    try:
        with Image.open(file_path) as img:
            img.verify()
        return True
    except Exception:
        return False


def collect_images_by_class(
    raw_dir: Path,
    field_dir: Path | None = None,
) -> Tuple[Dict[str, List[Path]], List[str]]:
    """Collect valid image paths grouped by class directory name."""
    if not raw_dir.exists():
        raise FileNotFoundError(
            f"PlantVillage directory not found at '{raw_dir}'. "
            "See docs/DATASET_PREPARATION.md for download and folder instructions."
        )

    class_map: Dict[str, List[Path]] = {}
    corrupted: List[str] = []

    sources = [raw_dir]
    if field_dir and field_dir.exists():
        sources.append(field_dir)

    for source_root in sources:
        for class_dir in sorted(p for p in source_root.iterdir() if p.is_dir()):
            cls_name = class_dir.name
            class_map.setdefault(cls_name, [])
            for item in sorted(class_dir.rglob("*")):
                if item.is_file():
                    if is_valid_image(item):
                        class_map[cls_name].append(item)
                    else:
                        corrupted.append(str(item))

    # Remove empty classes
    class_map = {k: v for k, v in class_map.items() if len(v) > 0}
    if not class_map:
        raise ValueError(f"No valid class image folders found inside '{raw_dir}'.")

    return class_map, corrupted


def prepare_splits(
    raw_dir: Path = DEFAULT_RAW_DIR,
    field_dir: Path | None = DEFAULT_FIELD_DIR,
    output_dir: Path = DEFAULT_PROCESSED_DIR,
    train_ratio: float = 0.75,
    val_ratio: float = 0.15,
    test_ratio: float = 0.10,
    seed: int = RANDOM_SEED,
    clean_output: bool = False,
    max_per_class: int | None = None,
) -> Dict[str, object]:
    """Split PlantVillage + optional field images into train/val/test directories."""
    total_ratio = train_ratio + val_ratio + test_ratio
    if abs(total_ratio - 1.0) > 1e-6:
        raise ValueError("train_ratio + val_ratio + test_ratio must equal 1.0")

    class_map, corrupted = collect_images_by_class(raw_dir, field_dir)

    if clean_output and output_dir.exists():
        shutil.rmtree(output_dir)

    for split in ("train", "val", "test"):
        (output_dir / split).mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    summary = {
        "total_classes": len(class_map),
        "corrupted_files_skipped": len(corrupted),
        "splits": {"train": 0, "val": 0, "test": 0},
        "per_class": {},
    }

    for cls_name, files in class_map.items():
        shuffled = list(files)
        rng.shuffle(shuffled)
        if max_per_class is not None and max_per_class > 0:
            shuffled = shuffled[:max_per_class]
        n = len(shuffled)
        n_train = max(1, int(n * train_ratio))
        n_val = max(1, int(n * val_ratio)) if n >= 3 else 0
        n_test = max(0, n - n_train - n_val)
        if n >= 3 and n_test == 0:
            n_train = max(1, n_train - 1)
            n_test = 1

        split_slices = {
            "train": shuffled[:n_train],
            "val": shuffled[n_train : n_train + n_val],
            "test": shuffled[n_train + n_val :],
        }

        summary["per_class"][cls_name] = {}
        for split_name, split_files in split_slices.items():
            dest_dir = output_dir / split_name / cls_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            for idx, src in enumerate(split_files):
                dest_name = f"{idx:05d}_{src.name}"
                shutil.copy2(src, dest_dir / dest_name)
            summary["splits"][split_name] += len(split_files)
            summary["per_class"][cls_name][split_name] = len(split_files)

    summary_path = output_dir / "dataset_summary.json"
    summary_path.write_text(json.dumps(summary, indent=2), encoding="utf-8")
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare PlantVillage + field image splits.")
    parser.add_argument("--raw-dir", type=Path, default=DEFAULT_RAW_DIR)
    parser.add_argument("--field-dir", type=Path, default=DEFAULT_FIELD_DIR)
    parser.add_argument("--output-dir", type=Path, default=DEFAULT_PROCESSED_DIR)
    parser.add_argument("--train-ratio", type=float, default=0.75)
    parser.add_argument("--val-ratio", type=float, default=0.15)
    parser.add_argument("--test-ratio", type=float, default=0.10)
    parser.add_argument("--clean", action="store_true")
    parser.add_argument("--max-per-class", type=int, default=None, help="Optional cap per class for faster CPU runs.")
    args = parser.parse_args()

    result = prepare_splits(
        raw_dir=args.raw_dir,
        field_dir=args.field_dir,
        output_dir=args.output_dir,
        train_ratio=args.train_ratio,
        val_ratio=args.val_ratio,
        test_ratio=args.test_ratio,
        clean_output=args.clean,
        max_per_class=args.max_per_class,
    )
    print(json.dumps(result, indent=2))


if __name__ == "__main__":
    main()
