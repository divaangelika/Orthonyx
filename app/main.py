from fastapi import FastAPI
from contextlib import asynccontextmanager
from app.db.database import init_db
from app.api import api_router
from app.core.error_handler import ExceptionMiddleware
from fastapi import FastAPI, Request
from fastapi.responses import JSONResponse, HTMLResponse
from fastapi.exceptions import RequestValidationError
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from fastapi import Request, Form
import httpx


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Fungsi lifespan ini menangani proses startup dan shutdown aplikasi.
    # Saat aplikasi dijalankan, dia akan memanggil init_db() untuk memastikan database siap digunakan.
    await init_db()
    yield
    print("App shutdown cleanly.")


# Membuat instance utama FastAPI
app = FastAPI(lifespan=lifespan) # lifespan dihubungkan ke app di sini supaya startup/shutdown bisa otomatis jalan.

# Ini konfigurasi template engine Jinja2 untuk render halaman HTML.
# Jadi API-nya bisa menampilkan halaman web, bukan hanya JSON.
templates = Jinja2Templates(directory="app/templates")


# Menambahkan middleware untuk penanganan error kustom
app.add_middleware(ExceptionMiddleware)
# Middleware ini berfungsi menangkap error global dan menampilkannya dalam format yang konsisten.
# Tujuannya agar semua error API dikontrol dengan satu format, bukan acak tergantung exception-nya.


# Menggabungkan semua router (auth dan symptom) ke dalam app utama
app.include_router(api_router) # Dengan include_router, auth dan symptom bisa dikembangkan terpisah tanpa ganggu main.py.


# Global Exception Handler untuk 400 Bad Request
@app.exception_handler(RequestValidationError)
async def validation_exception_handler(request: Request, exc: RequestValidationError):
    # Handler ini dipanggil setiap ada request dengan format data yang salah.
    # Dengan ini, kita bisa kasih respons rapi dengan status 400, bukan error traceback bawaan FastAPI.
    return JSONResponse(
        status_code=400,
        content={"detail": exc.errors(), "body": exc.body},
    )


# --- Landing Page ---

# Endpoint utama "/" akan menampilkan halaman index.html, yang berisikan button Sign Up dan Login.
@app.get("/", response_class=HTMLResponse)
async def read_root(request: Request):
    return templates.TemplateResponse("index.html", {"request": request})


# --- UI Routes ---

# Halaman signup untuk user baru. Menggunakan template signup.html dari folder app/templates.
@app.get("/signup", response_class=HTMLResponse)
async def signup_page(request: Request):
    return templates.TemplateResponse("signup.html", {"request": request})

# Halaman login untuk user yang sudah punya akun. Menggunakan template login.html dari folder app/templates.
@app.get("/login", response_class=HTMLResponse)
async def login_page(request: Request):
    return templates.TemplateResponse("login.html", {"request": request})

# Halaman form input gejala (symptom checker). Menggunakan template symptom_check.html dari folder app/templates.
@app.get("/symptom-check", response_class=HTMLResponse)
async def symptom_check_page(request: Request):
    return templates.TemplateResponse("symptom_check.html", {"request": request})

# Halaman untuk melihat history symptom check user. Menggunakan template history.html dari folder app/templates.
@app.get("/history", response_class=HTMLResponse)
async def history_page(request: Request):
    return templates.TemplateResponse("history.html", {"request": request})