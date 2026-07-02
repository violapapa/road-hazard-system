"""Remap the compact Roboflow source into the four-class YOLO contract."""

import argparse
import json
import random
import re
import shutil
from collections import Counter, defaultdict
from pathlib import Path

import yaml

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}
SOURCE_SPLITS = ("train", "valid", "val", "test")
TARGET_SPLITS = ("train", "val", "test")
SPLIT_RATIOS = {"train": 0.70, "val": 0.20, "test": 0.10}
TARGET_NAMES = ["pothole", "debris", "pedestrian_at_risk", "flood"]


def normalize_name(value: str) -> str:
    return re.sub(r"[^a-z0-9]+", "_", value.casefold()).strip("_")


def target_class(source_name: str) -> int | None:
    normalized = normalize_name(source_name)
    if normalized == "pothole":
        return 0
    if normalized == "debris":
        return 1
    if normalized in {"person", "injured_person"}:
        return 2
    if normalized in {"flood", "flooding"} or normalized.startswith("flod_"):
        return 3
    return None


def read_names(data_yaml: Path) -> dict[int, str]:
    document = yaml.safe_load(data_yaml.read_text(encoding="utf-8"))
    names = document.get("names")
    if isinstance(names, list):
        return dict(enumerate(str(name) for name in names))
    if isinstance(names, dict):
        return {int(index): str(name) for index, name in names.items()}
    raise ValueError(f"{data_yaml} has no valid names list or mapping")


def as_detection(parts: list[str]) -> tuple[float, float, float, float]:
    coordinates = [float(value) for value in parts]
    if len(coordinates) == 4:
        x_center, y_center, width, height = coordinates
    elif len(coordinates) >= 6 and len(coordinates) % 2 == 0:
        xs = coordinates[0::2]
        ys = coordinates[1::2]
        x_min, x_max = min(xs), max(xs)
        y_min, y_max = min(ys), max(ys)
        x_center = (x_min + x_max) / 2
        y_center = (y_min + y_max) / 2
        width = x_max - x_min
        height = y_max - y_min
    else:
        raise ValueError("expected a YOLO box or segmentation polygon")
    values = (x_center, y_center, width, height)
    if not all(0.0 <= value <= 1.0 for value in values):
        raise ValueError("coordinates outside [0,1]")
    if width <= 0 or height <= 0:
        raise ValueError("non-positive box")
    return values


def convert_label(label_path: Path, names: dict[int, str]) -> tuple[list[str], Counter[int]]:
    output: list[str] = []
    counts: Counter[int] = Counter()
    for line_number, line in enumerate(
        label_path.read_text(encoding="utf-8").splitlines(), start=1
    ):
        if not line.strip():
            continue
        parts = line.split()
        try:
            source_id = int(parts[0])
            source_name = names[source_id]
            class_id = target_class(source_name)
            if class_id is None:
                continue
            box = as_detection(parts[1:])
        except (KeyError, ValueError) as exc:
            raise ValueError(f"{label_path}:{line_number}: {exc}") from exc
        output.append(
            f"{class_id} " + " ".join(f"{coordinate:.6f}" for coordinate in box)
        )
        counts[class_id] += 1
    return output, counts


def source_group(stem: str) -> str:
    """Collapse Roboflow augmentation hashes to the original source identity."""
    return stem.split(".rf.", maxsplit=1)[0]


def stratified_split(
    records: dict[str, dict[str, object]], seed: int = 42
) -> dict[str, list[str]]:
    """Create deterministic 70/20/10 multi-label splits without source leakage."""
    total = len(records)
    capacities = {
        "train": int(total * SPLIT_RATIOS["train"]),
        "val": int(total * SPLIT_RATIOS["val"]),
    }
    capacities["test"] = total - capacities["train"] - capacities["val"]
    presence = Counter(
        class_id
        for record in records.values()
        for class_id in record["classes"]  # type: ignore[union-attr]
    )
    desired = {
        split: {
            class_id: presence[class_id] * SPLIT_RATIOS[split]
            for class_id in range(4)
        }
        for split in TARGET_SPLITS
    }
    remaining_size = {split: float(capacities[split]) for split in TARGET_SPLITS}
    assignments = {split: [] for split in TARGET_SPLITS}
    unassigned = set(records)
    rng = random.Random(seed)
    tie_breaker = {name: rng.random() for name in sorted(records)}

    while unassigned:
        remaining_presence = Counter(
            class_id
            for name in unassigned
            for class_id in records[name]["classes"]  # type: ignore[union-attr]
        )
        labeled_classes = [
            class_id for class_id, count in remaining_presence.items() if count > 0
        ]
        if labeled_classes:
            rarest = min(labeled_classes, key=lambda item: (remaining_presence[item], item))
            candidates = [
                name
                for name in unassigned
                if rarest in records[name]["classes"]  # type: ignore[operator]
            ]
        else:
            rarest = None
            candidates = list(unassigned)
        candidates.sort(key=lambda name: (tie_breaker[name], name))

        for name in candidates:
            if name not in unassigned:
                continue
            available = [
                split
                for split in TARGET_SPLITS
                if len(assignments[split]) < capacities[split]
            ]
            if not available:
                raise RuntimeError("No split capacity remains")
            chosen = max(
                available,
                key=lambda split: (
                    desired[split][rarest] if rarest is not None else 0.0,
                    remaining_size[split],
                    -TARGET_SPLITS.index(split),
                ),
            )
            assignments[chosen].append(name)
            unassigned.remove(name)
            remaining_size[chosen] -= 1
            for class_id in records[name]["classes"]:  # type: ignore[union-attr]
                desired[chosen][class_id] -= 1

    return assignments


def prepare_dataset(
    source: Path, destination: Path, seed: int = 42
) -> dict[str, Counter[int]]:
    names = read_names(source / "data.yaml")
    mapped_source_classes = {
        name: target_class(name)
        for name in names.values()
        if target_class(name) is not None
    }
    if set(mapped_source_classes.values()) != set(range(4)):
        raise ValueError(
            "Source dataset does not cover all target classes; mapped classes: "
            f"{mapped_source_classes}"
        )

    grouped: dict[str, list[dict[str, object]]] = defaultdict(list)
    for source_split in SOURCE_SPLITS:
        image_dir = source / source_split / "images"
        label_dir = source / source_split / "labels"
        if not image_dir.exists():
            continue
        for image_path in sorted(image_dir.iterdir()):
            if image_path.suffix.lower() not in IMAGE_SUFFIXES:
                continue
            label_path = label_dir / f"{image_path.stem}.txt"
            if not label_path.exists():
                raise ValueError(f"Missing label for {image_path}")
            converted, image_counts = convert_label(label_path, names)
            grouped[source_group(image_path.stem)].append(
                {
                    "image": image_path,
                    "labels": converted,
                    "counts": image_counts,
                    "classes": frozenset(image_counts),
                }
            )

    if not grouped:
        raise ValueError("No source image/label pairs were found")
    records = {
        group: sorted(items, key=lambda item: str(item["image"]))[0]
        for group, items in grouped.items()
    }
    assignments = stratified_split(records, seed)
    split_counts: dict[str, Counter[int]] = {}
    manifest_images: dict[str, int] = {}
    for split, group_names in assignments.items():
        output_images = destination / "images" / split
        output_labels = destination / "labels" / split
        output_images.mkdir(parents=True, exist_ok=True)
        output_labels.mkdir(parents=True, exist_ok=True)
        counts: Counter[int] = Counter()
        for group in group_names:
            record = records[group]
            image_path = record["image"]
            if not isinstance(image_path, Path):
                raise TypeError("Invalid image record")
            output_name = f"{group}{image_path.suffix.lower()}"
            shutil.copy2(image_path, output_images / output_name)
            labels = record["labels"]
            if not isinstance(labels, list):
                raise TypeError("Invalid label record")
            (output_labels / f"{group}.txt").write_text(
                "\n".join(labels) + ("\n" if labels else ""), encoding="utf-8"
            )
            counts.update(record["counts"])  # type: ignore[arg-type]
        split_counts[split] = counts
        manifest_images[split] = len(group_names)

    for split, counts in split_counts.items():
        missing = [TARGET_NAMES[index] for index in range(4) if counts[index] == 0]
        if missing:
            raise ValueError(f"{split} has no instances for: {', '.join(missing)}")

    manifest = {
        "source": "https://universe.roboflow.com/first-project-kjfx1/segmentation-k4eoh",
        "source_version": 3,
        "license": "CC BY 4.0",
        "target_names": TARGET_NAMES,
        "source_mapping": mapped_source_classes,
        "split_seed": seed,
        "split_ratios": SPLIT_RATIOS,
        "exported_images": sum(len(items) for items in grouped.values()),
        "unique_source_images": len(records),
        "duplicate_augmentations_excluded": sum(len(items) - 1 for items in grouped.values()),
        "images": manifest_images,
        "instances": {
            split: {TARGET_NAMES[index]: counts[index] for index in range(4)}
            for split, counts in split_counts.items()
        },
    }
    (destination / "source_manifest.json").write_text(
        json.dumps(manifest, indent=2) + "\n", encoding="utf-8"
    )
    return split_counts


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument(
        "destination", type=Path, default=Path("datasets/road_hazards"), nargs="?"
    )
    args = parser.parse_args()
    counts = prepare_dataset(args.source, args.destination)
    for split, split_counts in counts.items():
        print(split, dict(sorted(split_counts.items())))


if __name__ == "__main__":
    main()
