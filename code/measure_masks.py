"""Measure 2D integer instance masks; zero is background."""
import argparse
import csv
from pathlib import Path

import numpy as np
from PIL import Image


def measure(path):
    with Image.open(path) as image:
        if image.n_frames != 1:
            raise ValueError(f"{path.name}: expected a single-plane TIFF")
        labels = np.asarray(image)
    if labels.ndim != 2 or labels.dtype.kind not in "iu" or labels.min() < 0:
        raise ValueError(f"{path.name}: expected nonnegative integer labels")
    values, sizes = np.unique(labels, return_counts=True)
    return [(int(v), int(s)) for v, s in zip(values, sizes) if v > 0]


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input_dir", type=Path)
    parser.add_argument("output_dir", type=Path, help="New directory for the two CSVs")
    args = parser.parse_args()
    masks = sorted(p for p in args.input_dir.iterdir() if p.is_file()
                   and p.name.lower().endswith(("_masks.tif", "_masks.tiff")))
    if not masks:
        parser.error("No *_masks.tif or *_masks.tiff files found")
    results = [(p.name, measure(p)) for p in masks]
    args.output_dir.mkdir(parents=True, exist_ok=False)
    with (args.output_dir / "aggregate_measurements_long.csv").open("w", newline="") as obj, (
        args.output_dir / "aggregate_summary_by_image.csv"
    ).open("w", newline="") as summary:
        objects, fields = csv.writer(obj), csv.writer(summary)
        objects.writerow(["image_id", "original_label", "area_px2"])
        fields.writerow(["image_id", "aggregate_count", "total_area_px2", "mean_area_px2"])
        for name, rows in results:
            objects.writerows((name, label, size) for label, size in rows)
            total = sum(size for _, size in rows)
            fields.writerow([name, len(rows), total, total / len(rows) if rows else ""])


if __name__ == "__main__":
    main()
