# MediBot – AI Healthcare Assistance Platform

Full-stack healthcare assistance platform built with **React.js + Python + Flask + MySQL**.

## Core Features
1. **Healthcare Information Chatbot**: Multi-session AI clinical assistant with emergency red-flag triage, structured guidance, vitals-aware context, and direct specialist referral.
2. **Appointment Discovery & Booking**: Filter specialists by specialty, city, telehealth availability, and rating; book in-person or telehealth visits with double-booking protection.
3. **Health Data Visualization**: Interactive SVG trend charts for Blood Pressure (Systolic/Diastolic), Heart Rate & SpO2, Blood Glucose, and Daily Physical Activity, plus vitals logging and history management.
4. **AI-Based Health Information Assistance & Profile**: Personalized longitudinal insights synthesized from patient vitals, allergies, and chronic conditions, with optional Gemini/OpenAI API enhancement.

## Project Structure
- `backend/` — Flask REST API, SQLAlchemy models, MySQL schema (`schema.sql`), clinical NLP engine (`app/services/ai_engine.py`), and `pytest` suite (`tests/test_api.py`).
- `frontend/` — React.js + Vite web application (`src/components/`).
- `docker-compose.yml` — Optional MySQL 8.0 container initialized with `backend/schema.sql`.

## Running Locally

### Quick Start (Windows PowerShell, no Docker required)
```powershell
.\start.ps1
```
This ensures `.env` exists, skips Docker automatically when MySQL is unavailable (using SQLite fallback), and launches both the Flask backend (`http://127.0.0.1:5000`) and Vite frontend (`http://127.0.0.1:5173`).

### 1. Database (MySQL 8.0 — Optional)
Start MySQL via Docker (optional) or point `.env` to an existing MySQL instance:
```powershell
copy .env.example .env
docker compose up -d
```
If Docker/MySQL is not running locally and `DB_FALLBACK_SQLITE=true` is set (default in `.env.example`), the Flask backend automatically falls back to `backend/instance/medibot.db` for seamless local development.

### 2. Backend (Python + Flask)
```powershell
cd backend
.\.venv\Scripts\python.exe run.py
```
Backend runs at `http://127.0.0.1:5000`. Run tests with:
```powershell
cd backend
.\.venv\Scripts\python.exe -m pytest -v
```

### 3. Frontend (React.js)
```powershell
cd frontend
npm run dev
```
Frontend runs at `http://127.0.0.1:5173` (with `/api` proxied to `http://127.0.0.1:5000`).

### Demo Patient Credentials
- **Email**: `alex.morgan@medibot.health`
- **Password**: `medibot123`
