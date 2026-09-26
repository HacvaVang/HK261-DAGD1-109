from fastapi import APIRouter, HTTPException, status, Depends, UploadFile, File
import service.parsers_service as parsers_service

router = APIRouter(prefix = "/parsers")

@router.post("/parse-swagger")
async def parse_swagger(spec_file: UploadFile = File(...)):
    content = await spec_file.read()  # bytes
    result = await parsers_service.handle_parse(content, filename=spec_file.filename)
    return result