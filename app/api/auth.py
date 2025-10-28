from fastapi import APIRouter, Depends, HTTPException, status, Request
from fastapi.responses import RedirectResponse
from pydantic import BaseModel, Field
from typing import Optional
from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy.exc import IntegrityError
import secrets
from app.db.database import get_db
from app.models.users import User
from app.utils.hashing import hash_password, verify_password

# Membuat router untuk mengelompokkan endpoint authentication
router = APIRouter()


# --- Schema untuk request data dari client ---

# Struktur data untuk endpoint /signup
class SignupRequest(BaseModel):
    username: str = Field(..., min_length=3) # Username wajib dan minimal 3 karakter
    password: str = Field(..., min_length=3)

# Struktur data untuk endpoint /signin
class SigninRequest(BaseModel):
    username: str = Field(..., min_length=3) # Username wajib
    password: str = Field(..., min_length=3)


# Endpoint untuk registrasi user baru
@router.post("/signup", status_code=201)
async def signup(req: SignupRequest, db: AsyncSession = Depends(get_db)):
    # Generate API key unik (token panjang acak)
    api_key = secrets.token_urlsafe(32)
    
    # Hash password jika user mengisi password
    password_hash = hash_password(req.password) if req.password else None

    # Buat instance user baru untuk disimpan di database
    new_user = User(
        username=req.username,
        api_key=api_key,
        password_hash=password_hash
    )

    try:
        db.add(new_user) # Tambahkan user ke session database
        await db.commit() # Simpan perubahan (INSERT)
        await db.refresh(new_user) # Refresh agar dapat ID terbaru dari DB
    except IntegrityError:
        # Jika username sudah terdaftar
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_400_BAD_REQUEST,
            detail="Username already exists"
        )
    except Exception as e:
        # Error lain (misalnya koneksi DB gagal)
        await db.rollback()
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to create user: {str(e)}"
        )

    # Jika berhasil, kembalikan username dan API key ke client
    return {"username": new_user.username, "api_key": new_user.api_key}


# Endpoint untuk login user
@router.post("/signin")
async def signin(req: SigninRequest, db: AsyncSession = Depends(get_db)):
    try:
        # Cari user berdasarkan username di tabel users
        result = await db.execute(select(User).where(User.username == req.username))
        user = result.scalar_one_or_none()  # Ambil satu user atau None jika tidak ada

        # Jika user tidak ditemukan
        if not user:
            raise HTTPException(status_code=status.HTTP_400_BAD_REQUEST, detail="User not found")

        # Jika user memiliki password hash
        if user.password_hash:

            # Jika user tidak isi password atau password salah, maka tolak
            if not req.password or not verify_password(req.password, user.password_hash):
                raise HTTPException(status_code=status.HTTP_401_UNAUTHORIZED, detail="Invalid credentials")

        # Jika semua ok, kirim username & api_key
        return {"username": user.username, "api_key": user.api_key}

    except HTTPException:
        # Supaya exception di atas tidak ditangani dua kali
        raise
    except Exception as e:
        # Error umum lainnya
        raise HTTPException(
            status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
            detail=f"Failed to login: {str(e)}"
        )


# Endpoint untuk logout user
@router.get("/logout")
async def logout(request: Request):
    # Menghapus session dari user
    request.session.clear()

    # Redirect user kembali ke halaman utama
    return RedirectResponse(url="/", status_code=303)
