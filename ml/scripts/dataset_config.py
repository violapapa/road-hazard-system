"""Resolve a portable dataset YAML into an ignored absolute runtime YAML."""

from pathlib import Path

import yaml


def materialize_data_config(data_config: Path, output: Path) -> tuple[Path, Path]:
    source = data_config.resolve()
    document = yaml.safe_load(source.read_text(encoding="utf-8"))
    configured_root = Path(document["path"])
    dataset_root = (
        configured_root
        if configured_root.is_absolute()
        else (source.parent / configured_root).resolve()
    )
    document["path"] = dataset_root.as_posix()
    output = output.resolve()
    output.parent.mkdir(parents=True, exist_ok=True)
    output.write_text(yaml.safe_dump(document, sort_keys=False), encoding="utf-8")
    return output, dataset_root
