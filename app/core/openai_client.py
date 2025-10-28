import os
import aiohttp
from app.core.config import OPENAI_API_KEY, OPENAI_API_URL, OPENAI_MODEL, settings

# Default fallback jika URL model tidak ditemukan di file .env
# Ini penting agar aplikasi tetap bisa jalan walau environment variable belum diset.
# DEFAULT_OPENAI_URL = "https://models.inference.ai.azure.com/openai/deployments/gpt-4o/chat/completions"

# Flag untuk menentukan apakah aplikasi sedang dijalankan dengan mode mock (tanpa API asli)
# Biasanya digunakan untuk testing agar tidak membuang biaya token OpenAI.
USE_MOCK = settings.USE_MOCK_OPENAI


# Fungsi utama untuk menganalisis gejala pasien menggunakan model AI
async def analyze_with_openai(prompt: str) -> str:
    # Jika mode mock diaktifkan, sistem tidak memanggil API sungguhan.
    # Ini membantu testing berjalan cepat dan konsisten.
    if USE_MOCK:
        return f"[MOCKED] Analisis gejala untuk prompt: {prompt}"

    # Ambil konfigurasi API dari environment (.env)
    api_key = settings.OPENAI_API_KEY
    base_url = settings.OPENAI_API_URL
    model = settings.OPENAI_MODEL

    # Header autentikasi API
    headers = {
        "Authorization": f"Bearer {api_key}",
        "Content-Type": "application/json",
        "Accept": "application/json"
    }

    # Payload berisi perintah dan data yang dikirim ke model OpenAI
    # "system" menentukan peran AI (virtual doctor), dan "user" berisi input pasien.
    payload = {
        "model": model,
        "messages": [
            {
                "role": "system",
                "content": (
                    "As a virtual doctor, please analyze the symptoms experienced by the patient and provide a possible diagnosis based on the given information. After giving the initial diagnosis, also provide recommended treatments or recovery steps, starting from: 1. Simple self-checks or home remedies that can be done independently, 2. Up to recommendations on when the patient should visit a doctor or healthcare facility for further examination. If the provided symptoms are insufficient for an accurate assessment, please ask what additional details are needed to make the diagnosis more precise. Do not add any additional symbol like # or * that used to bold texts or heading text. Display the output as if the patient is asking you directly."
                )
            },
            {"role": "user", "content": prompt}
        ],
        "temperature": 0.7,  # Mengatur variasi jawaban (0 = kaku, 1 = kreatif)
        "max_tokens": 500    # Batas maksimal panjang output
    }

    try:
        # Gunakan aiohttp untuk melakukan request asynchronous ke OpenAI API
        # Async dipilih agar tidak memblokir request lain di FastAPI.
        async with aiohttp.ClientSession() as session:
            async with session.post(base_url, headers=headers, json=payload) as response:
                # Jika status bukan 200, berarti API gagal dipanggil (misal rate limit atau key salah)
                if response.status != 200:
                    text = await response.text()
                    raise Exception(f"{response.status}: Failed to get AI response: {text}")

                # Ambil hasil JSON dan ekstrak isi analisis dari response model
                data = await response.json()
                return data["choices"][0]["message"]["content"]

    except Exception as e:
        # Tangkap semua error dan lempar kembali dengan pesan yang mudah dilacak
        raise Exception(f"OpenAI API failed: {str(e)}")
