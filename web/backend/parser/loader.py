import json
import tempfile
import os
import yaml
from prance import ResolvingParser


class SpecLoadError(Exception):
    """Raised khi file không parse được hoặc không hợp lệ."""
    pass


def load_spec(content: bytes, filename: str = "spec.yaml") -> dict:
    suffix = ".json" if filename.endswith(".json") else ".yaml"

    with tempfile.NamedTemporaryFile(
        mode="wb", suffix=suffix, delete=False
    ) as tmp_file:
        tmp_file.write(content)
        tmp_path = tmp_file.name

    try:
        parser = ResolvingParser(tmp_path, backend="openapi-spec-validator")
        spec = parser.specification
        return spec
    except Exception as e:
        try:
            text = content.decode("utf-8")
            if suffix == ".json":
                return json.loads(text)
            return yaml.safe_load(text)
        except Exception:
            raise SpecLoadError(f"Không thể parse spec file: {e}") from e
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def detect_spec_version(spec: dict) -> str:
    if "openapi" in spec:
        return spec["openapi"]
    if "swagger" in spec:
        return spec["swagger"]
    return "unknown"