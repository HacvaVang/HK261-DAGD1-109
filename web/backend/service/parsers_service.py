from parser.models import ParseResponse
from parser.loader import SpecLoadError
import parser.pipeline as pipeline


async def handle_parse(content: bytes, filename: str) -> ParseResponse:
    if not content:
        return ParseResponse(status="error", message="File rỗng hoặc không đọc được nội dung.")
    try:
        result = pipeline.run(content, filename=filename)
    except SpecLoadError as e:
        return ParseResponse(status="error", message=f"Không parse được spec: {e}")
    except Exception as e:
        return ParseResponse(status="error", message=f"Lỗi không xác định khi parse: {e}")

    return ParseResponse(status="success", data=result)