from fastapi import APIRouter
from app.api import symptom_check, auth

api_router = APIRouter()

# Daftarkan semua router
api_router.include_router(auth.router, prefix="/auth", tags=["Auth"])
api_router.include_router(symptom_check.router, prefix="/symptom", tags=["Symptom Checker"])
