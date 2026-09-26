from fastapi import APIRouter, HTTPException, status, Depends

async def handle_parse(content: bytes, filename: str):
    return content