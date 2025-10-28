Medical Symptom Checker API

Overview
This project is a Medical Symptom Checker backend built with FastAPI. It allows users to:
- Sign up and receive a unique API key
- Submit symptoms for AI-powered analysis using OpenAI GPT-4o
- Retrieve previous symptom checks (history)
- Handle concurrent requests asynchronously

Tech Stack
- Python 3.14.0
- FastAPI for the backend
- SQLAlchemy (async) for database operations
- SQLite (can be swapped with PostgreSQL or MySQL)
- OpenAI GPT-4o API for symptom analysis
- HTTPX / ASGITransport for async testing
- pytest & pytest-asyncio for end-to-end tests

Setup Instructions
1. Clone the repository
   git clone <your-repo-url>
   cd medical-symptom-checker

2. Create virtual environment
   python -m venv venv
   source venv/bin/activate  (Linux/macOS)
   venv\Scripts\activate     (Windows)

3. Install dependencies
   pip install -r requirements.txt

4. Environment Variables
   Create a .env file in the root folder:
   OPENAI_API_KEY=your_openai_api_key_here
   (Do not commit .env to the repository)

5. Run the app
   uvicorn app.main:app --reload
   The API will run at http://127.0.0.1:8000

API Endpoints

Authentication
POST /auth/signup
- Register a new user and get a unique API key
- Request: {"username": "your_username", "password": "your_password"}
- Response: {"username": "your_username", "api_key": "generated_api_key"}

POST /auth/signin
- Login existing user and retrieve API key
- Request: {"username": "your_username", "password": "your_password"}
- Response: {"username": "your_username", "api_key": "existing_api_key"}

Symptom Analysis
POST /symptom/symptom-check
- Submit symptoms for AI analysis
- Requires API key in header: x-api-key
- Request: {"age": 35, "sex": "female", "symptoms": "headache and fever for 2 days", "duration": "2 days", "severity": 7}
- Response: {"id": "uuid", "userId": "uuid", "timestamp": "2025-10-26T12:00:00Z", "input": {...}, "analysis": "Based on the symptoms provided...", "status": "completed"}

GET /symptom/symptom-history
- Retrieve previous symptom analyses
- Requires API key in header: x-api-key
- Response: {"user": "your_username", "history_count": 2, "symptom_history": [{"id": "uuid", "timestamp": "...", "input": {...}, "analysis": "...", "status": "completed"}]}

Testing
- Run end-to-end tests:
  pytest -v
- Tests include:
  - Signup → Symptom check → History retrieval workflow
  - Concurrent symptom check requests
  - Validation of status codes and analysis output

Notes / Best Practices
- Async/await patterns implemented for concurrent requests
- API keys stored securely in the database and used for all protected endpoints
- Retries with exponential backoff for OpenAI API failures
- Proper HTTP status codes:
  201 Created for successful symptom check
  200 OK for successful retrieval
  400 Bad Request for invalid inputs
  401 Unauthorized for invalid API key
  500 Internal Server Error for OpenAI API or server failures

Future Improvements (Optional / Bonus)
- Rate limiting per user
- Frontend interface (HTML + JS)
- Logging & monitoring
- Response caching for repeated symptom analysis
- Unit & integration tests with mocked OpenAI responses

License
This project is for take-home assignment purposes only.
