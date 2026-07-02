"""Convert RDD2022 Pascal VOC pothole annotations into YOLO class 0."""

import argparse
import shutil
import xml.etree.ElementTree as ET
from pathlib import Path

POTHOLE_CODE = "D40"
POTHOLE_CLASS_ID = 0
IMAGE_SUFFIXES = (".jpg", ".jpeg", ".png")


def convert_box(
    xmin: float,
    ymin: float,
    xmax: float,
    ymax: float,
    width: float,
    height: float,
) -> tuple[float, float, float, float]:
    xmin, xmax = sorted((max(0.0, xmin), min(width, xmax)))
    ymin, ymax = sorted((max(0.0, ymin), min(height, ymax)))
    box_width = xmax - xmin
    box_height = ymax - ymin
    if box_width <= 0 or box_height <= 0:
        raise ValueError("Annotation contains a non-positive bounding box.")
    return (
        (xmin + xmax) / 2 / width,
        (ymin + ymax) / 2 / height,
        box_width / width,
        box_height / height,
    )


def convert_annotation(xml_path: Path) -> list[str]:
    root = ET.parse(xml_path).getroot()
    width = float(root.findtext("size/width", "0"))
    height = float(root.findtext("size/height", "0"))
    if width <= 0 or height <= 0:
        raise ValueError(f"Invalid image dimensions in {xml_path}")
    labels: list[str] = []
    for item in root.findall("object"):
        if item.findtext("name") != POTHOLE_CODE:
            continue
        box = item.find("bndbox")
        if box is None:
            continue
        converted = convert_box(
            float(box.findtext("xmin", "0")),
            float(box.findtext("ymin", "0")),
            float(box.findtext("xmax", "0")),
            float(box.findtext("ymax", "0")),
            width,
            height,
        )
        labels.append(
            f"{POTHOLE_CLASS_ID} " + " ".join(f"{value:.6f}" for value in converted)
        )
    return labels


def find_image(images: Path, stem: str) -> Path | None:
    for suffix in IMAGE_SUFFIXES:
        candidate = images / f"{stem}{suffix}"
        if candidate.is_file():
            return candidate
    return None


def convert_dataset(
    annotations: Path,
    images: Path,
    output: Path,
    prefix: str,
    include_negatives: bool,
) -> tuple[int, int]:
    image_output = output / "images"
    label_output = output / "labels"
    image_output.mkdir(parents=True, exist_ok=True)
    label_output.mkdir(parents=True, exist_ok=True)
    converted_images = 0
    pothole_instances = 0
    for xml_path in sorted(annotations.glob("*.xml")):
        labels = convert_annotation(xml_path)
        if not labels and not include_negatives:
            continue
        image_path = find_image(images, xml_path.stem)
        if image_path is None:
            raise FileNotFoundError(f"Image missing for {xml_path.name}")
        output_stem = f"{prefix}_{xml_path.stem}" if prefix else xml_path.stem
        shutil.copy2(
            image_path, image_output / f"{output_stem}{image_path.suffix.lower()}"
        )
        (label_output / f"{output_stem}.txt").write_text(
            "\n".join(labels) + ("\n" if labels else ""), encoding="utf-8"
        )
        converted_images += 1
        pothole_instances += len(labels)
    return converted_images, pothole_instances


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--annotations", type=Path, required=True)
    parser.add_argument("--images", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--prefix", default="rdd2022")
    parser.add_argument("--include-negatives", action="store_true")
    args = parser.parse_args()
    images, instances = convert_dataset(
        args.annotations,
        args.images,
        args.output,
        args.prefix,
        args.include_negatives,
    )
    print(f"Converted {images} images with {instances} pothole instances.")


if __name__ == "__main__":
    main()
