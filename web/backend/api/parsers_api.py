from fastapi import APIRouter, UploadFile, File, HTTPException, status

from parser.models import ParseResponse
from service import parsers_service

router = APIRouter(prefix = "/parsers")

ALLOWED_EXTENSIONS = (".yaml", ".yml", ".json")
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB, điều chỉnh theo nhu cầu


@router.post("/parse-swagger", response_model=ParseResponse)
async def parse_swagger(spec_file: UploadFile = File(...)):
    if not spec_file.filename.lower().endswith(ALLOWED_EXTENSIONS):
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail=f"Chỉ hỗ trợ file {ALLOWED_EXTENSIONS}",
        )

    content = await spec_file.read()
    if len(content) > MAX_FILE_SIZE:
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="File vượt quá kích thước cho phép (5MB).",
        )

    result = await parsers_service.handle_parse(content, filename=spec_file.filename)
    return result