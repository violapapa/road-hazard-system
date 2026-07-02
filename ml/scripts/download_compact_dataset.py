"""Download the selected public Roboflow dataset without embedding credentials."""

import argparse
import os
from pathlib import Path

WORKSPACE = "first-project-kjfx1"
PROJECT = "segmentation-k4eoh"
VERSION = 3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument(
        "--output", type=Path, default=Path("datasets/roboflow_compact_raw")
    )
    args = parser.parse_args()

    api_key = os.environ.get("ROBOFLOW_API_KEY")
    if not api_key:
        raise SystemExit(
            "ROBOFLOW_API_KEY is not set. Create a free Roboflow account, copy its "
            "private API key, and set it only in this terminal session."
        )
    try:
        from roboflow import Roboflow
    except ImportError as exc:
        raise SystemExit(
            "Install downloader dependencies first: "
            "python -m pip install -r requirements-download.txt"
        ) from exc

    args.output.parent.mkdir(parents=True, exist_ok=True)
    project = Roboflow(api_key=api_key).workspace(WORKSPACE).project(PROJECT)
    project.version(VERSION).download("yolov8", location=str(args.output))
    print(f"Downloaded {WORKSPACE}/{PROJECT} v{VERSION} to {args.output}")


if __name__ == "__main__":
    main()
