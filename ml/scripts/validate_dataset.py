"""Validate YOLO labels and the required four-class dataset contract."""

import argparse
from collections import Counter
from pathlib import Path

CLASS_COUNT = 4
SPLITS = ("train", "val", "test")
IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def validate_dataset(root: Path) -> dict[str, Counter[int]]:
    counts: dict[str, Counter[int]] = {}
    errors: list[str] = []
    for split in SPLITS:
        image_dir = root / "images" / split
        label_dir = root / "labels" / split
        images = {
            path.stem: path
            for path in image_dir.glob("**/*")
            if path.suffix.lower() in IMAGE_SUFFIXES
        }
        labels = {path.stem: path for path in label_dir.glob("**/*.txt")}
        missing = sorted(images.keys() - labels.keys())
        orphaned = sorted(labels.keys() - images.keys())
        if missing:
            errors.append(f"{split}: {len(missing)} images lack labels")
        if orphaned:
            errors.append(f"{split}: {len(orphaned)} labels lack images")

        split_counts: Counter[int] = Counter()
        for label_path in labels.values():
            for line_number, line in enumerate(
                label_path.read_text(encoding="utf-8").splitlines(), start=1
            ):
                parts = line.split()
                if len(parts) != 5:
                    errors.append(f"{label_path}:{line_number}: expected 5 values")
                    continue
                try:
                    class_id = int(parts[0])
                    coordinates = [float(value) for value in parts[1:]]
                except ValueError:
                    errors.append(f"{label_path}:{line_number}: non-numeric label")
                    continue
                if not 0 <= class_id < CLASS_COUNT:
                    errors.append(
                        f"{label_path}:{line_number}: invalid class {class_id}"
                    )
                if not all(0.0 <= value <= 1.0 for value in coordinates):
                    errors.append(
                        f"{label_path}:{line_number}: coordinates outside [0,1]"
                    )
                if coordinates[2] <= 0 or coordinates[3] <= 0:
                    errors.append(f"{label_path}:{line_number}: non-positive box")
                split_counts[class_id] += 1
        counts[split] = split_counts

    for class_id in range(CLASS_COUNT):
        if counts.get("train", Counter())[class_id] == 0:
            errors.append(f"train: class {class_id} has no instances")
    if errors:
        raise ValueError("Dataset validation failed:\n- " + "\n- ".join(errors))
    return counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("root", type=Path)
    args = parser.parse_args()
    counts = validate_dataset(args.root)
    for split, class_counts in counts.items():
        print(split, dict(sorted(class_counts.items())))


if __name__ == "__main__":
    main()
