# app/db/database.py
import os
from sqlalchemy.ext.asyncio import AsyncSession, create_async_engine
from sqlalchemy.orm import declarative_base, sessionmaker
from contextlib import asynccontextmanager


# Di sini kita membuat path database yang bisa fleksibel.
# Database yang dipakai otomatis pakai main.db di folder app/db.
DB_PATH = os.getenv("TEST_DB_PATH", "app/db/main.db")
DATABASE_URL = f"sqlite+aiosqlite:///{DB_PATH}"

# --- Engine & Session Setup ---

# create_async_engine digunakan untuk koneksi database asynchronous. Dengan ini, FastAPI bisa menjalankan query tanpa "nge-freeze" aplikasi.
engine = create_async_engine(DATABASE_URL, echo=False, future=True)

# async_session membuat sesi database baru setiap kali dibutuhkan (misalnya di setiap request API).
async_session = sessionmaker(engine, expire_on_commit=False, class_=AsyncSession)


# --- ORM Base ---

# Semua model (misalnya User, SymptomRequest, dll) akan mewarisi dari Base ini.
# Base adalah "induk" yang digunakan SQLAlchemy untuk tahu tabel apa saja yang perlu dibuat.
Base = declarative_base()


# --- Init DB ---

# init_db() akan dipanggil sekali di awal aplikasi (saat startup).
# Tujuannya untuk memastikan semua tabel yang didefinisikan di model sudah ada di database.
async def init_db():
    # Membuat tabel dari model ORM yang sudah didefinisikan.
    async with engine.begin() as conn:
        # Import model-model agar Base tahu semua deklarasi tabel
        from app.models import users, symptom_requests
        await conn.run_sync(Base.metadata.create_all)


# --- Dependency (untuk route & test) ---

# get_db() ini dipakai di setiap route yang butuh interaksi dengan database. Misalnya di endpoint signup, login, atau symptom-checker.
async def get_db():
    async with async_session() as session:
        try:
            yield session
        finally:
            await session.close()
