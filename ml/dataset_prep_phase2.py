"""Phase 2 leak-free, deduplicated, group-aware PlantVillage dataset preparation."""

from __future__ import annotations

import argparse
import hashlib
import json
import random
import re
import shutil
from collections import defaultdict
from pathlib import Path
from typing import Dict, List, Tuple

from ml.config import DEFAULT_DATA_DIR, DEFAULT_FIELD_DIR, RANDOM_SEED
from ml.dataset_prep import is_valid_image

PHASE2_RAW_DEFAULT = DEFAULT_DATA_DIR / "raw" / "PlantVillage_repo" / "raw" / "color"
PHASE2_PROCESSED_DEFAULT = DEFAULT_DATA_DIR / "processed_phase2"


def extract_leaf_group_id(filename: str) -> str:
    """Normalize PlantVillage filenames so copy/flip/rot variants of one leaf share a group ID."""
    if "___" in filename:
        suffix = filename.split("___", 1)[1].rsplit(".", 1)[0].lower()
        cleaned = re.sub(r"(\s+copy(\s+\d+)?|_copy(\s*\d+)?|_flip|_rot\d*)+$", "", suffix)
        return cleaned.strip()
    return Path(filename).stem.lower()


def collect_deduplicated_groups(
    raw_dir: Path,
    field_dir: Path | None = None,
) -> Tuple[Dict[str, Dict[str, List[Path]]], Dict[str, int]]:
    """Collect valid images grouped by (class, leaf_group_id) while removing exact SHA-256 duplicates."""
    if not raw_dir.exists():
        raise FileNotFoundError(f"Raw dataset directory not found: '{raw_dir}'")

    sources = [raw_dir]
    if field_dir and field_dir.exists():
        sources.append(field_dir)

    seen_hashes: set[str] = set()
    grouped: Dict[str, Dict[str, List[Path]]] = {}
    stats = {
        "total_scanned": 0,
        "corrupted_skipped": 0,
        "exact_sha256_duplicates_removed": 0,
        "copy_filenames_seen": 0,
        "multi_image_groups_collapsed": 0,
    }

    for source_root in sources:
        for class_dir in sorted(p for p in source_root.iterdir() if p.is_dir()):
            cls_name = class_dir.name
            grouped.setdefault(cls_name, defaultdict(list))
            for item in sorted(class_dir.rglob("*")):
                if not item.is_file():
                    continue
                stats["total_scanned"] += 1
                if not is_valid_image(item):
                    stats["corrupted_skipped"] += 1
                    continue

                digest = hashlib.sha256(item.read_bytes()).hexdigest()
                if digest in seen_hashes:
                    stats["exact_sha256_duplicates_removed"] += 1
                    continue
                seen_hashes.add(digest)

                if "copy" in item.name.lower():
                    stats["copy_filenames_seen"] += 1

                group_id = extract_leaf_group_id(item.name)
                grouped[cls_name][group_id].append(item)

    # Remove empty classes and count collapsed multi-image groups
    final_grouped: Dict[str, Dict[str, List[Path]]] = {}
    for cls_name, cls_groups in grouped.items():
        if not cls_groups:
            continue
        final_grouped[cls_name] = {}
        for gid, paths in cls_groups.items():
            # Prefer non-copy canonical image when selecting group representative
            paths_sorted = sorted(paths, key=lambda p: ("copy" in p.name.lower(), p.name))
            if len(paths_sorted) > 1:
                stats["multi_image_groups_collapsed"] += len(paths_sorted) - 1
            final_grouped[cls_name][gid] = paths_sorted

    if not final_grouped:
        raise ValueError(f"No valid classes found under '{raw_dir}'.")

    return final_grouped, stats


def prepare_phase2_splits(
    raw_dir: Path = PHASE2_RAW_DEFAULT,
    field_dir: Path | None = DEFAULT_FIELD_DIR,
    output_dir: Path = PHASE2_PROCESSED_DEFAULT,
    train_ratio: float = 0.75,
    val_ratio: float = 0.15,
    test_ratio: float = 0.10,
    max_groups_per_class: int | None = 200,
    one_image_per_group: bool = True,
    seed: int = RANDOM_SEED,
    clean_output: bool = True,
) -> Dict[str, object]:
    """Create leak-free, group-aware, balanced train/val/test splits for Phase 2."""
    if abs(train_ratio + val_ratio + test_ratio - 1.0) > 1e-6:
        raise ValueError("train_ratio + val_ratio + test_ratio must equal 1.0")

    grouped, dedup_stats = collect_deduplicated_groups(raw_dir, field_dir)

    if clean_output and output_dir.exists():
        shutil.rmtree(output_dir)

    for split in ("train", "val", "test"):
        (output_dir / split).mkdir(parents=True, exist_ok=True)

    rng = random.Random(seed)
    summary: Dict[str, object] = {
        "total_classes": len(grouped),
        "deduplication_stats": dedup_stats,
        "max_groups_per_class": max_groups_per_class,
        "one_image_per_group": one_image_per_group,
        "splits": {"train": 0, "val": 0, "test": 0},
        "per_class": {},
    }

    for cls_name, cls_groups in grouped.items():
        group_ids = list(cls_groups.keys())
        rng.shuffle(group_ids)
        if max_groups_per_class is not None and max_groups_per_class > 0:
            group_ids = group_ids[:max_groups_per_class]

        n = len(group_ids)
        n_train = max(1, int(n * train_ratio))
        n_val = max(1, int(n * val_ratio)) if n >= 3 else 0
        n_test = max(0, n - n_train - n_val)
        if n >= 3 and n_test == 0:
            n_train = max(1, n_train - 1)
            n_test = 1

        split_groups = {
            "train": group_ids[:n_train],
            "val": group_ids[n_train : n_train + n_val],
            "test": group_ids[n_train + n_val :],
        }

        summary["per_class"][cls_name] = {}
        for split_name, gids in split_groups.items():
            dest_dir = output_dir / split_name / cls_name
            dest_dir.mkdir(parents=True, exist_ok=True)
            copied = 0
            for gid in gids:
                candidates = cls_groups[gid][:1] if one_image_per_group else cls_groups[gid]
                for src in candidates:
                    dest_name = f"{copied:05d}_{src.name}"
                    shutil.copy2(src, dest_dir / dest_name)
                    copied += 1
            summary["splits"][split_name] += copied
            summary["per_class"][cls_name][split_name] = copied

    (output_dir / "dataset_summary.json").write_text(
        json.dumps(summary, indent=2), encoding="utf-8"
    )
    return summary


def main() -> None:
    parser = argparse.ArgumentParser(description="Prepare Phase 2 group-aware PlantVillage splits.")
    parser.add_argument("--raw-dir", type=Path, default=PHASE2_RAW_DEFAULT)
    parser.add_argument("--field-dir", type=Path, default=DEFAULT_FIELD_DIR)
    parser.add_argument("--output-dir", type=Path, default=PHASE2_PROCESSED_DEFAULT)
    parser.add_argument("--max-groups-per-class", type=int, default=200)
    parser.add_argument("--seed", type=int, default=RANDOM_SEED)
    args = parser.parse_args()

    result = prepare_phase2_splits(
        raw_dir=args.raw_dir,
        field_dir=args.field_dir,
        output_dir=args.output_dir,
        max_groups_per_class=args.max_groups_per_class,
        seed=args.seed,
        clean_output=True,
    )
    print(
        json.dumps(
            {
                "total_classes": result["total_classes"],
                "deduplication_stats": result["deduplication_stats"],
                "splits": result["splits"],
            },
            indent=2,
        )
    )


if __name__ == "__main__":
    main()
