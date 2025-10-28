# app/utils/hashing.py
import hashlib
import os
import hmac
from typing import Tuple

# Fungsi ini membuat hash password yang aman menggunakan PBKDF2-HMAC-SHA256. Menghasilkan format string: "<salt_hex>$<hash_hex>"
def hash_password(password: str, salt: bytes = None) -> str:

    # Jika tidak diberikan salt, buat salt acak sepanjang 16 byte
    if salt is None:
        salt = os.urandom(16)

    # Gunakan algoritma PBKDF2 (Password-Based Key Derivation Function 2)
    # Iterasi 100.000 kali agar brute-force makin susah
    dk = hashlib.pbkdf2_hmac(
        "sha256", # algoritma hash yang digunakan
        password.encode(), # ubah password string ke bytes
        salt, # gunakan salt acak
        100_000 # jumlah iterasi hashing
    )

    # Gabungkan salt dan hash jadi satu string, dipisahkan dengan "$"
    return salt.hex() + "$" + dk.hex()

# Verifikasi apakah password yang dimasukkan cocok dengan hash yang tersimpan
def verify_password(password: str, stored: str) -> bool:
    try:
        # Pisahkan salt dan hash yang disimpan
        salt_hex, hash_hex = stored.split("$")
    except Exception:
        # Jika format tidak sesuai, langsung dianggap gagal
        return False

    # Ubah salt dari hex ke bytes lagi
    salt = bytes.fromhex(salt_hex)

    # Hash ulang password input dengan salt yang sama
    expected = hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 100_000)

    # Bandingkan hasil hash dengan hash yang tersimpan
    # Gunakan hmac.compare_digest agar aman dari timing attack
    return hmac.compare_digest(expected.hex(), hash_hex)
