from sqlalchemy import Column, Integer, String, DateTime, ForeignKey
from app.db.database import Base

class SymptomRequestModel(Base):
    __tablename__ = "symptom_requests"

     # ID ini auto-increment (karena tipe Integer), digunakan untuk identifikasi unik setiap user.
    id = Column(String, primary_key=True, index=True)

    # Tipe Integer karena id user pada tabel users bertipe Integer.
    # Foreign key dari tabel users kolom id
    user_id = Column(Integer, ForeignKey("users.id"), nullable=False)

    # Data input: usia pasien (disimpan tepat pada waktu request)
    age = Column(Integer)

    # Data input: jenis kelamin yang dikirim user. 
    sex = Column(String)

    # Deskripsi gejala dari user (misalnya. "fever and cough")
    symptoms = Column(String)

    # Lama gejala berlangsung (opsional)
    duration = Column(String, nullable=True)

    # Tingkat keparahan gejala, mis. skala 1-10 (opsional)
    severity = Column(Integer, nullable=True)

    # Hasil analisis AI. Simpan sebagai String.
    ai_response = Column(String)

    # Status request: misalnya. "processing", "completed" (default "completed" untuk kasus sederhana)
    status = Column(String, default="completed")

    # Waktu pembuatan record (UTC).
    created_at = Column(DateTime)
