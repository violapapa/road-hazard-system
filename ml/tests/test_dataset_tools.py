from pathlib import Path

import pytest

from scripts.convert_rdd2022 import convert_box
from scripts.prepare_compact_dataset import as_detection, target_class
from scripts.split_dataset import split_names
from scripts.validate_dataset import validate_dataset


def test_split_is_deterministic_and_70_20_10() -> None:
    names = [f"image-{index}" for index in range(10)]

    first = split_names(names, seed=42)
    second = split_names(list(reversed(names)), seed=42)

    assert first == second
    assert {key: len(value) for key, value in first.items()} == {
        "train": 7,
        "val": 2,
        "test": 1,
    }


def test_rdd_box_conversion_is_normalized() -> None:
    assert convert_box(10, 20, 50, 60, 100, 100) == pytest.approx((0.3, 0.4, 0.4, 0.4))


def test_compact_source_class_mapping() -> None:
    assert target_class("Pothole") == 0
    assert target_class("Debris") == 1
    assert target_class("Injured_person") == 2
    assert target_class("person") == 2
    assert target_class("Flood") == 3
    assert target_class("flooding") == 3
    assert target_class("Flod - v2 2023-10-17 11:09am") == 3
    assert target_class("Damaged_vehicle") is None


def test_segmentation_polygon_is_converted_to_box() -> None:
    box = as_detection(
        ["0.1", "0.2", "0.5", "0.2", "0.5", "0.8", "0.1", "0.8"]
    )
    assert box == pytest.approx((0.3, 0.5, 0.4, 0.6))


def test_validator_accepts_all_four_classes(tmp_path: Path) -> None:
    for split in ("train", "val", "test"):
        image_dir = tmp_path / "images" / split
        label_dir = tmp_path / "labels" / split
        image_dir.mkdir(parents=True)
        label_dir.mkdir(parents=True)
        (image_dir / "sample.jpg").write_bytes(b"image")
        (label_dir / "sample.txt").write_text(
            "\n".join(f"{class_id} 0.5 0.5 0.2 0.2" for class_id in range(4)),
            encoding="utf-8",
        )

    counts = validate_dataset(tmp_path)

    assert counts["train"] == {0: 1, 1: 1, 2: 1, 3: 1}


def test_validator_rejects_out_of_range_coordinates(tmp_path: Path) -> None:
    for split in ("train", "val", "test"):
        (tmp_path / "images" / split).mkdir(parents=True)
        (tmp_path / "labels" / split).mkdir(parents=True)
        (tmp_path / "images" / split / "sample.jpg").write_bytes(b"image")
        (tmp_path / "labels" / split / "sample.txt").write_text(
            "0 1.2 0.5 0.2 0.2", encoding="utf-8"
        )

    with pytest.raises(ValueError, match="coordinates outside"):
        validate_dataset(tmp_path)
