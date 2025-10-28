# app/models/users.py
from sqlalchemy import Column, Integer, String
from app.db.database import Base

class User(Base):
    __tablename__ = "users"

    # ID ini auto-increment (karena tipe Integer), digunakan untuk identifikasi unik setiap user.
    id = Column(Integer, primary_key=True, index=True)

    # Username wajib diisi dan harus unik, supaya tidak ada dua orang yang memakai username yang sama.
    username = Column(String, unique=True, nullable=False)

    # API key ini berfungsi untuk mengautentikasi request dari user tanpa harus login ulang setiap kali.
    api_key = Column(String, unique=True, nullable=False)

    # Disimpan dalam bentuk hash, bukan password asli (demi keamanan).
    password_hash = Column(String, nullable=False)