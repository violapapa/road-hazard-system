"""Create a deterministic 70/20/10 YOLO dataset split."""

import argparse
import random
import shutil
from pathlib import Path

IMAGE_SUFFIXES = {".jpg", ".jpeg", ".png", ".webp"}


def split_names(names: list[str], seed: int = 42) -> dict[str, list[str]]:
    shuffled = sorted(names)
    random.Random(seed).shuffle(shuffled)
    total = len(shuffled)
    train_end = int(total * 0.70)
    val_end = train_end + int(total * 0.20)
    return {
        "train": shuffled[:train_end],
        "val": shuffled[train_end:val_end],
        "test": shuffled[val_end:],
    }


def split_dataset(source: Path, destination: Path, seed: int = 42) -> None:
    images = {
        path.stem: path
        for path in (source / "images").iterdir()
        if path.suffix.lower() in IMAGE_SUFFIXES
    }
    labels = {path.stem: path for path in (source / "labels").glob("*.txt")}
    names = sorted(images.keys() & labels.keys())
    if not names:
        raise ValueError("No matched image/label pairs were found.")
    for split, split_items in split_names(names, seed).items():
        image_output = destination / "images" / split
        label_output = destination / "labels" / split
        image_output.mkdir(parents=True, exist_ok=True)
        label_output.mkdir(parents=True, exist_ok=True)
        for name in split_items:
            shutil.copy2(images[name], image_output / images[name].name)
            shutil.copy2(labels[name], label_output / labels[name].name)


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("source", type=Path)
    parser.add_argument("destination", type=Path)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    split_dataset(args.source, args.destination, args.seed)


if __name__ == "__main__":
    main()
