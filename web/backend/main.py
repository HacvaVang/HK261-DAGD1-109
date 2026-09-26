from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from api.parsers_api import router as parsers_router
from contextlib import asynccontextmanager
from pathlib import Path
import os
app = FastAPI()

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:8000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"]
)

app.include_router(parsers_router)

@app.get("/")
async def root():
    return {
        "status": "Online",
        "message": "Welcome to AI-Assisted-API-Vulnerability-Scanner-for-automated-security-testing"
    }