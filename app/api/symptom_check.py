import uuid
from datetime import datetime
from fastapi import APIRouter, Depends, HTTPException, status
from sqlalchemy import insert, select
from sqlalchemy.ext.asyncio import AsyncSession
from pydantic import BaseModel, Field
from typing import Optional
import asyncio
from enum import Enum
from app.core.security import get_current_user
from app.db.database import get_db
from app.models.symptom_requests import SymptomRequestModel
from app.core.openai_client import analyze_with_openai

# Router ini berfungsi sebagai 'pengelompokan endpoint' untuk fitur symptom check.
router = APIRouter()

# --- Enum untuk validasi sex ---

# Enum ini membatasi input agar hanya tiga nilai valid yang bisa diterima.
# Ini mencegah user salah input seperti “famale” atau “F” yang bisa ganggu analisis.
class SexEnum(str, Enum):
    male = "male"
    female = "female"
    other = "other"


# --- Pydantic model untuk request ---
# Model ini mendefinisikan struktur dan validasi request body.
# FastAPI otomatis mengecek semua field sebelum masuk ke logic utama, sehingga developer tidak perlu menulis validasi manual.
class SymptomRequest(BaseModel):
    age: int = Field(..., ge=0, le=120)
    sex: SexEnum
    symptoms: str
    duration: Optional[str] = None
    severity: Optional[int] = Field(None, ge=1, le=10)


# --- POST /symptom-check ---
@router.post("/symptom-check", status_code=201)
async def symptom_check(
    request: SymptomRequest,

    # Depends(get_current_user) memastikan hanya user yang login bisa mengakses endpoint ini.
    current_user: dict = Depends(get_current_user),


    # Depends(get_db) memberikan koneksi database aktif ke fungsi ini.
    db: AsyncSession = Depends(get_db)
):
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized: API key invalid or missing")

    try:
        # --- Mempersiapkan prompt untuk OpenAI ---
        # Prompt ini berfungsi sebagai input deskriptif yang dikirim ke model AI.
        prompt = f"""
        Age: {request.age}
        Sex: {request.sex}
        Symptoms: {request.symptoms}
        Duration: {request.duration}
        Severity: {request.severity}
        """


        # --- Retry OpenAI call (max 3x, exponential backoff) ---
        # Bagian ini menambahkan mekanisme retry otomatis kalau panggilan ke OpenAI gagal.
        # Ini menunjukkan aplikasi dirancang *fault-tolerant* — tidak langsung error saat API gagal sesaat.
        max_retries = 3
        delay = 1
        for attempt in range(max_retries):
            try:
                ai_response = await analyze_with_openai(prompt)
                break
            except Exception as e:
                if attempt < max_retries - 1:
                    await asyncio.sleep(delay)
                    delay *= 2
                else:
                    raise HTTPException(status_code=500, detail=f"OpenAI API failed: {str(e)}")


        # --- Insert ke DB ---
        entry_id = str(uuid.uuid4())
        created_at = datetime.utcnow()

        stmt = insert(SymptomRequestModel).values(
            id=entry_id,
            user_id=current_user["id"],
            age=request.age,
            sex=request.sex,
            symptoms=request.symptoms,
            duration=request.duration,
            severity=request.severity,
            ai_response=ai_response,
            status="completed",
            created_at=created_at
        )

        # Semua data permintaan (termasuk hasil analisis AI) disimpan di tabel symptom_requests.
        # Penyimpanan ini memungkinkan user meninjau kembali history diagnosisnya.
        await db.execute(stmt)
        await db.commit()


        # --- Response akhir ke user ---
        return {
            "id": entry_id,
            "userId": current_user["id"],
            "timestamp": created_at.isoformat() + "Z",
            "input": {
                "age": request.age,
                "sex": request.sex,
                "symptoms": request.symptoms,
                "duration": request.duration,
                "severity": request.severity
            },
            "analysis": ai_response,
            "status": "completed"
        }
        # Response disusun agar mengikuti format JSON yang konsisten dan mudah dipahami frontend/UI.

    # Error handling di sini menjaga agar semua kesalahan dikirim ke user dengan format yang rapi, bukan error trace Python mentah.
    except HTTPException:
        raise
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to process symptom check: {str(e)}")


# --- GET /symptom-history ---
@router.get("/symptom-history")
async def get_symptom_history(
    current_user: dict = Depends(get_current_user),
    db: AsyncSession = Depends(get_db)
):
    # Hanya user login yang bisa melihat history mereka.
    if not current_user:
        raise HTTPException(status_code=401, detail="Unauthorized: API key invalid or missing")

    try:
        # --- Ambil semua riwayat berdasarkan user_id ---
        stmt = select(SymptomRequestModel).where(
            SymptomRequestModel.user_id == current_user["id"]
        ).order_by(SymptomRequestModel.created_at.desc())

        result = await db.execute(stmt)

        # scalars().all() memastikan kita dapat list object hasil query, bukan tuple mentah.
        rows = result.scalars().all()

        if not rows:
            return {"message": "Belum ada data symptom history untuk user ini."}

        # --- Format hasil menjadi list JSON-friendly ---
        history_list = []
        for r in rows:
            history_list.append({
                "id": r.id,
                "timestamp": r.created_at.isoformat() + "Z",
                "input": {
                    "age": r.age,
                    "sex": r.sex,
                    "symptoms": r.symptoms,
                    "duration": r.duration,
                    "severity": r.severity
                },
                "analysis": r.ai_response,
                "status": r.status
            })

        return {
            "user": current_user["username"],
            "history_count": len(history_list),
            "symptom_history": history_list
        }
        # Response ini dikembalikan dalam format JSON terstruktur agar mudah digunakan di UI history.

    # Menangani kemungkinan error DB, misal koneksi terputus.
    except Exception as e:
        raise HTTPException(status_code=500, detail=f"Failed to fetch symptom history: {str(e)}")
