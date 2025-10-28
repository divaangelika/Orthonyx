from fastapi import Header, HTTPException, status, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import text
from app.db.database import get_db


# --- Dependency untuk validasi API key ---

# Fungsi ini bertugas memvalidasi API key setiap kali endpoint dilindungi dipanggil.
# Jika API key valid, maka return info user.
# Jika tidak valid, maka raise HTTP 401 Unauthorized.
async def get_current_user(
    x_api_key: str = Header(...),  # Header wajib: X-API-Key
    db: AsyncSession = Depends(get_db)  # Inject koneksi DB untuk query
):

    # Query manual untuk mencari user berdasarkan API key
    query = text("SELECT * FROM users WHERE api_key = :api_key")
    result = await db.execute(query, {"api_key": x_api_key})
    user = result.mappings().first()  # ambil hasil pertama sebagai dict-like object

    # Jika tidak ditemukan user dengan API key tsb
    if not user:
        raise HTTPException(
            status_code=status.HTTP_401_UNAUTHORIZED,
            detail="Invalid or missing API key"
        )

    # Return dict user agar bisa dipakai di endpoint
    return dict(user)
