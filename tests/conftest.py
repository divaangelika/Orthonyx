import os
import asyncio
import pytest
from unittest.mock import AsyncMock, patch
from app.db.database import init_db


@pytest.fixture(scope="session")
def event_loop():
    # Gunakan satu event loop untuk semua test async
    loop = asyncio.get_event_loop_policy().new_event_loop()
    yield loop
    loop.close()


@pytest.fixture(scope="function", autouse=True)
async def initialize_database(monkeypatch):
    # Pastikan DB test selalu bersih sebelum setiap test.
    test_db_path = "app/db/test_db.sqlite"
    monkeypatch.setenv("TEST_DB_PATH", test_db_path)

    # Hapus database lama agar hasil test selalu fresh
    if os.path.exists(test_db_path):
        os.remove(test_db_path)

    await init_db()
    yield


@pytest.fixture(autouse=True)
def mock_openai_response(monkeypatch):
    # Mock fungsi analyze_with_openai agar tidak call API asli.
    async def fake_analyze_with_openai(prompt: str) -> str:
        print("✅ MOCKED analyze_with_openai CALLED")
        return "Possible diagnosis: Flu (mocked)"

    # Patch di tempat fungsinya dipanggil
    monkeypatch.setattr("app.api.symptom_check.analyze_with_openai", fake_analyze_with_openai)
