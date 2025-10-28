import os
import pytest
import asyncio
from httpx import AsyncClient, ASGITransport
from app.main import app
from app.db.database import Base, engine
import time
import uuid
from unittest.mock import patch

@pytest.fixture(autouse=True, scope="function")
async def reset_db():
    # Pastikan DB test selalu bersih sebelum setiap test.
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.drop_all)
        await conn.run_sync(Base.metadata.create_all)


@pytest.mark.asyncio
async def test_full_e2e_flow():
    # End-to-end test: signup -> signin -> symptom-checker -> history 
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # --- Signup ---
        username = f"testuser_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        assert signup_resp.status_code in [200, 201], f"Signup failed: {signup_resp.text}"
        api_key = signup_resp.json()["api_key"]

        # --- Symptom Checker ---
        resp = await client.post(
            "/symptom/symptom-check",
            headers={"x-api-key": api_key},
            json={
                "age": 30,
                "sex": "female",
                "symptoms": "fever and cough",
                "duration": "3 days",
                "severity": 7
            }
        )
        assert resp.status_code == 201
        assert "Possible" in resp.json()["analysis"]

        # --- History ---
        history_resp = await client.get(
            "/symptom/symptom-history",
            headers={"x-api-key": api_key}
        )
        assert history_resp.status_code == 200
        assert len(history_resp.json()) > 0


@pytest.mark.asyncio
async def test_concurrent_requests():
    # Test beberapa symptom analysis secara bersamaan
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # Signup user unik per test
        username = f"concurrent_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        assert signup_resp.status_code in [200, 201], f"Signup failed: {signup_resp.text}"
        api_key = signup_resp.json()["api_key"]

        # Simulasi beberapa symptom checks secara bersamaan
        async def run_symptom_check(symptom_text):
            return await client.post(
                "/symptom/symptom-check",
                headers={"x-api-key": api_key},
                json={
                    "age": 25,
                    "sex": "male",
                    "symptoms": symptom_text,
                    "duration": "3 days",
                    "severity": 5
                }
            )

        tasks = [
            run_symptom_check("fever and sore throat"),
            run_symptom_check("headache and nausea"),
            run_symptom_check("back pain and fatigue")
        ]

        results = await asyncio.gather(*tasks)
        for res in results:
            assert res.status_code == 201, f"Concurrent request failed: {res.text}"
            assert "analysis" in res.json()

@pytest.mark.asyncio
async def test_concurrent_multiple_users():
    # Test beberapa symptom analysis secara bersamaan pada beberapa users
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        
        async def create_user_and_check(symptom_text):
            username = f"user_{uuid.uuid4().hex[:6]}"
            signup_resp = await client.post("/auth/signup", json={
                "username": username,
                "password": "testpass"
            })
            api_key = signup_resp.json()["api_key"]

            resp = await client.post(
                "/symptom/symptom-check",
                headers={"x-api-key": api_key},
                json={
                    "age": 25,
                    "sex": "female",
                    "symptoms": symptom_text,
                    "duration": "2 days",
                    "severity": 6
                }
            )
            return resp

        # Simulasi beberapa user berbeda kirim request bersamaan
        tasks = [
            create_user_and_check("fever and cough"),
            create_user_and_check("stomach pain and nausea"),
            create_user_and_check("sore throat and chills"),
            create_user_and_check("fatigue and dizziness")
        ]

        results = await asyncio.gather(*tasks)
        for res in results:
            assert res.status_code == 201, f"Failed: {res.text}"
            assert "analysis" in res.json()

@pytest.mark.asyncio
async def test_invalid_api_key_symptom_check():
    # Test kalau invalid API key returns 401 Unauthorized
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # signup user untuk valid key reference (tapi kita pakai key salah)
        username = f"user_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        assert signup_resp.status_code in [200, 201]
        
        # pakai key yang salah
        resp = await client.post(
            "/symptom/symptom-check",
            headers={"x-api-key": "invalid_key"},
            json={
                "age": 30,
                "sex": "female",
                "symptoms": "fever",
                "duration": "2 days",
                "severity": 5
            }
        )
        assert resp.status_code == 401
        assert "Invalid or missing API key" in resp.text


@pytest.mark.asyncio
async def test_invalid_input_symptom_check():
    # Test kalau invalid input returns 400 Bad Request
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # signup user baru
        username = f"user_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        api_key = signup_resp.json()["api_key"]

        resp = await client.post(
            "/symptom/symptom-check",
            headers={"x-api-key": api_key},
            json={
                "age": -1,  # invalid input
                "sex": "female",
                "symptoms": "fever",
                "duration": "2 days",
                "severity": 5
            }
        )
        assert resp.status_code == 400
        assert "age" in resp.text


@pytest.mark.asyncio
async def test_openai_failure(monkeypatch):
    # Test kalau OpenAI API gagal returns 500
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # signup user baru
        username = f"user_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        api_key = signup_resp.json()["api_key"]

        # patch fungsi OpenAI untuk simulasi gagal
        async def fail_openai(prompt):
            raise Exception("Simulated OpenAI failure")
        monkeypatch.setattr("app.api.symptom_check.analyze_with_openai", fail_openai)

        resp = await client.post(
            "/symptom/symptom-check",
            headers={"x-api-key": api_key},
            json={
                "age": 30,
                "sex": "female",
                "symptoms": "fever",
                "duration": "2 days",
                "severity": 5
            }
        )
        assert resp.status_code == 500
        assert "OpenAI API failed" in resp.text


@pytest.mark.asyncio
async def test_empty_history():
    # Test symptom history yang kosong returns proper message
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        # signup user baru
        username = f"user_{uuid.uuid4().hex[:6]}"
        signup_resp = await client.post("/auth/signup", json={
            "username": username,
            "password": "testpass"
        })
        api_key = signup_resp.json()["api_key"]

        resp = await client.get(
            "/symptom/symptom-history",
            headers={"x-api-key": api_key}
        )
        assert resp.status_code == 200
        assert "No symptom history available" in resp.text
