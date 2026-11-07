from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
import service.parsers_service as parsers_service

router = APIRouter(prefix = "/parsers")

<<<<<<< Updated upstream
@router.post("/parse-swagger")
=======
router = APIRouter()

ALLOWED_EXTENSIONS = (".yaml", ".yml", ".json")
MAX_FILE_SIZE = 5 * 1024 * 1024  # 5MB


@router.post("/parse-swagger", response_model=ParseResponse)
>>>>>>> Stashed changes
async def parse_swagger(spec_file: UploadFile = File(...)):
    content = await spec_file.read()  # bytes
    result = await parsers_service.handle_parse(content, filename=spec_file.filename)
    return result