# Recovered InvestAI prototype
The base project was recovered from investai_mvp.zip (October 5, 2026). The backend main.py and requirements.txt were replaced in this NEW copy with the exact contents of main_ai.py (v0.5.0) and requirements_ai.txt. The frontend src/main.jsx was replaced with the exact contents of main_fixed.jsx. Original earlier standalone revisions are preserved in archive/. The original saved files were not modified.

The original README describes v0.1.0 and its mocked data; it is historical, not a description of the active code.

## Local setup (Mac)
1. In Terminal, enter the extracted investai_mvp/backend folder.
2. Run python3 -m venv .venv; source .venv/bin/activate; pip install -r requirements.txt
3. Copy .env.example to .env, fill your own API keys locally, and keep .env private.
4. Run uvicorn main:app --reload
5. In a separate terminal, enter investai_mvp/frontend and run npm install, then npm run dev.
6. Open the local URL Vite displays (normally http://localhost:5173).

This is a recovered prototype, not production software. Current API credentials, data entitlements, browser rendering and real OpenAI calls were not verified. Do not publish it publicly yet. Do not commit keys. See the accompanying roadmap for bugs and launch gates.

## Mock test
The recovery session passed nine backend route/formatting checks with simulated Finnhub and OpenAI responses. To repeat after installing Python dependencies, install httpx and run python tests/smoke_mock.py from the project root. The test swaps the SDK with a stub, makes no external calls, and does not validate actual SDK compatibility or provider connectivity.
