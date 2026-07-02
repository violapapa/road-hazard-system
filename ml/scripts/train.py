"""Train the roadmap-specified YOLOv8 detector from a checked configuration."""

import argparse
from pathlib import Path

import yaml
from ultralytics import YOLO

from dataset_config import materialize_data_config
from validate_dataset import validate_dataset


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--config", type=Path, default=Path("configs/train.yaml"))
    args = parser.parse_args()
    config = yaml.safe_load(args.config.read_text(encoding="utf-8"))
    data_config = Path(config["data"])
    runtime_data, dataset_root = materialize_data_config(
        data_config, Path("runs/data.runtime.yaml")
    )
    validate_dataset(dataset_root)
    config["data"] = str(runtime_data)
    if "project" in config:
        config["project"] = str(Path(config["project"]).resolve())
    model_name = config.pop("model")
    model = YOLO(model_name)
    model.train(**config)


if __name__ == "__main__":
    main()
