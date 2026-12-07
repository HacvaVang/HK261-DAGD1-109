import json
import logging
import tempfile
import os
from typing import List, Tuple

import yaml
from prance import ResolvingParser

logger = logging.getLogger(__name__)

MAX_REASON_LEN = 300   # lỗi của validator có thể dài hàng trăm dòng: chỉ giữ phần đầu


class SpecLoadError(Exception):
    """Raised khi file không parse được hoặc không hợp lệ."""
    pass


def _short(e: Exception) -> str:
    text = str(e).strip().splitlines()
    first = text[0] if text else type(e).__name__
    return first if len(first) <= MAX_REASON_LEN else first[:MAX_REASON_LEN] + "..."


def load_spec(content: bytes, filename: str = "spec.yaml") -> Tuple[dict, List[str]]:
    """
    Trả về (spec, warnings).
    Bình thường spec được prance kiểm tra hợp lệ và giải $ref. Nếu prance báo lỗi, vẫn đọc thô
    bằng json/yaml để không bỏ cả file vì một lỗi nhỏ, nhưng ghi lại lý do vào warnings:
    spec đó chưa được kiểm tra hợp lệ, kết quả parse cần xem lại.
    """
    suffix = ".json" if filename.lower().endswith(".json") else ".yaml"

    with tempfile.NamedTemporaryFile(
        mode="wb", suffix=suffix, delete=False
    ) as tmp_file:
        tmp_file.write(content)
        tmp_path = tmp_file.name

    try:
        parser = ResolvingParser(tmp_path, backend="openapi-spec-validator")
        return parser.specification, []
    except Exception as e:
        try:
            text = content.decode("utf-8")
            spec = json.loads(text) if suffix == ".json" else yaml.safe_load(text)
        except Exception:
            raise SpecLoadError(f"Không thể parse spec file: {_short(e)}") from e
        if not isinstance(spec, dict):
            raise SpecLoadError("Nội dung file không phải một object OpenAPI/Swagger.") from e
        reason = _short(e)
        logger.warning("Spec %s không qua được kiểm tra hợp lệ, dùng bản đọc thô: %s", filename, reason)
        return spec, [
            "Spec không qua được kiểm tra hợp lệ (openapi-spec-validator); đã đọc thô, "
            f"chỉ giải $ref nội bộ. Lý do: {reason}"
        ]
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)


def detect_spec_version(spec: dict) -> str:
    if "openapi" in spec:
        return spec["openapi"]
    if "swagger" in spec:
        return spec["swagger"]
    return "unknown"
