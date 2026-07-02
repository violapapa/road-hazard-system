"""Evaluate final weights on the held-out test set and persist honest metrics."""

import argparse
import json
from datetime import UTC, datetime
from pathlib import Path

from ultralytics import YOLO

from dataset_config import materialize_data_config


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--weights", type=Path, required=True)
    parser.add_argument("--data", type=Path, default=Path("configs/data.yaml"))
    parser.add_argument("--output", type=Path, default=Path("runs/test_metrics.json"))
    args = parser.parse_args()
    if not args.weights.is_file():
        raise FileNotFoundError(f"Weights not found: {args.weights}")
    runtime_data, _ = materialize_data_config(
        args.data, Path("runs/data.runtime.yaml")
    )
    metrics = YOLO(str(args.weights)).val(
        data=str(runtime_data),
        split="test",
        plots=True,
        project=str(Path("runs/evaluate").resolve()),
        name="test",
        exist_ok=True,
    )
    per_class = {}
    for class_id, class_name in metrics.names.items():
        per_class[str(class_name)] = {
            "precision": float(metrics.box.p[class_id]),
            "recall": float(metrics.box.r[class_id]),
            "map50": float(metrics.box.ap50[class_id]),
            "map50_95": float(metrics.box.maps[class_id]),
        }
    report = {
        "evaluated_at": datetime.now(UTC).isoformat(),
        "weights": str(args.weights),
        "data": str(args.data.resolve()),
        "map50": float(metrics.box.map50),
        "map50_95": float(metrics.box.map),
        "precision": float(metrics.box.mp),
        "recall": float(metrics.box.mr),
        "per_class": per_class,
    }
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(report, indent=2), encoding="utf-8")
    print(json.dumps(report, indent=2))


if __name__ == "__main__":
    main()
