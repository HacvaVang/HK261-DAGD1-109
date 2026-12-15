"""
Ghim file spec để kết quả đo tái lập được: nếu spec bị sửa, test này fail.
Checksum tính sau khi đổi CRLF -> LF, vì Git trên Windows có thể đổi ký tự xuống dòng khi checkout.
Danh sách phiên bản đầy đủ (image digest, commit RESTler): web/REPRODUCIBILITY.md
"""
import hashlib
from pathlib import Path

import pytest

SPECS = Path(__file__).parent / "specs"

PINNED = {
    "crapi-openapi-spec.json": "9d57e0e76348a9a6bdff2c841ce791bb9de604a316b724074a998e3c484a4ace",
    "vampi-openapi3.yml": "35200f354f9c9968182fc19458295ed45bb4c368150348c46d5146a7e40a61c9",
    "petstore3.yaml": "57a3cdd1218cca97ccb10e9a2b294764a327af60d75e877fd14dcac8757664d9",
    "restaurant-openapi.json": "97ad8622bae2a589c0384617ccd19ed46bd996fa06ff4ceb4af096637909442b",
    "petclinic-openapi.yml": "a1a8ee2f853ebd8af89cd5a958158ac16550b5627da1cf59dca9736e95a597f4",
    "conduit-openapi.yml": "c5d1cfc6fad0d4c93d3294248e6521849255e17c084e5673204228154e80939b",
}


def _sha256_lf(path: Path) -> str:
    return hashlib.sha256(path.read_bytes().replace(b"\r\n", b"\n")).hexdigest()


@pytest.mark.parametrize("name,digest", sorted(PINNED.items()))
def test_spec_is_pinned(name, digest):
    assert _sha256_lf(SPECS / name) == digest, f"{name} đã thay đổi: cập nhật PINNED và REPRODUCIBILITY.md nếu cố ý"
