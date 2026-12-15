from collections.abc import Mapping
from pathlib import Path

import yaml

from .models import AbstractTemplate


def load_template(file_path: str | Path) -> AbstractTemplate:
    path = Path(file_path)
    data = yaml.safe_load(path.read_text(encoding="utf-8"))
    if not isinstance(data, Mapping):
        raise ValueError(f"Template file must contain a YAML mapping: {path}")
    return AbstractTemplate.model_validate(data)


def load_templates(directory: str | Path) -> list[AbstractTemplate]:
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(f"Template directory does not exist: {root}")

    paths = sorted(
        path
        for path in root.rglob("*")
        if path.is_file() and path.suffix.lower() in {".yaml", ".yml"}
    )
    return [load_template(path) for path in paths]
