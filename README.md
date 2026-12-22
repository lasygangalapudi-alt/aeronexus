# AeroNexus — Generative AI-Powered Multi-Agent Airport Disruption Management System

AeroNexus is a full-stack aviation operations command center that detects airport disruptions, orchestrates **7 specialized AI agents** via **LangGraph**, enforces **hard safety and regulatory constraints**, generates structured recovery plans with **human-in-the-loop approvals**, manages passenger communications, and maintains a complete exportable audit trail.

## Architecture Overview

- **Frontend**: React 18, TypeScript, Vite, Tailwind CSS, Framer Motion, Recharts, Lucide Icons
- **Backend**: Python FastAPI, REST APIs (Swagger at `/docs`), WebSockets (`/ws/ops`), PBKDF2 + JWT auth with RBAC (`admin`, `operator`)
- **Multi-Agent Orchestration**: LangGraph `StateGraph` coordinating 7 agents:
  1. **Flight Operations Agent** — schedule delays, cancellations, diversions & cascading dependencies
  2. **Weather Analysis Agent** — visibility, wind/gusts, runway spacing & recovery window
  3. **Gate Management Agent** — conflict detection, aircraft compatibility & safe alternative gates
  4. **Crew Management Agent** — hard duty-time ceiling (`14h`), min rest (`10h`), and type-rating enforcement
  5. **Baggage Management Agent** — delayed bags, transfer risks & rush-tag recovery recommendations
  6. **Passenger Communication Agent** — empathetic, accurate delay/cancellation/gate-change drafts
  7. **Central Coordinator Agent** — conflict synthesis, safety prioritization & 10-section recovery plan
- **LLM Integration**: Unified async provider supporting **Google Gemini API** (`GEMINI_API_KEY`) and **OpenAI API** (`OPENAI_API_KEY`). When no API key is configured, the system runs in an explicitly labeled **Deterministic Demo Mode**.
- **Database**: **MongoDB** via Motor (`MONGODB_URI`) across all 11 collections (`flights`, `disruptions`, `weather_data`, `gates`, `crew_members`, `baggage_records`, `agent_activities`, `recovery_plans`, `passenger_notifications`, `audit_logs`, `users`). If MongoDB is unreachable during local dev, it transparently falls back to a persisted local JSON store (`backend/data/db_snapshot.json`) and displays the active backend in the UI header and Settings page.

## Simulated vs. Live Data

All seeded operational records are explicitly tagged `data_source: "simulated"` and surfaced with a **SIMULATED DATA** badge in the command-center top bar. Passenger notifications operate in **simulated delivery mode** unless SMTP/webhook credentials are configured.

## Quick Start (Local Development)

### 1. Configure Environment
Copy `.env.example` to `backend/.env` and optionally set:
- `MONGODB_URI` (e.g. local MongoDB or MongoDB Atlas)
- `GEMINI_API_KEY` or `OPENAI_API_KEY` for live LLM reasoning
- `JWT_SECRET` for production

### 2. Start the Backend (FastAPI + LangGraph)
```powershell
cd backend
.venv\Scripts\activate
pip install -r requirements.txt
uvicorn app.main:app --reload --port 8000
```
- API & Swagger docs: `http://localhost:8000/docs`

### 3. Start the Frontend (React + Vite)
```powershell
cd frontend
npm install
npm run dev
```
- Command Center UI: `http://localhost:5173`

### Optional: Docker Compose (with MongoDB 7)
```bash
docker compose up --build
```

## Demo Credentials
| Role | Email | Password |
| --- | --- | --- |
| **Administrator** | `admin@aeronexus.aero` | `AeroAdmin@2026` |
| **Airport Operator** | `operator@aeronexus.aero` | `AeroOps@2026` |

## Built-in Demonstration Scenario (Flight AI101)
Click **Run AI101 Scenario** on the Overview page (or **RUN AI AGENTS** in the AI Agent Control Center) to run the full 7-agent workflow on **Flight AI101 (B787-8, DEL → BOM)** delayed 90 minutes due to adverse weather:
1. Detects cascading impact across `AI677`, `UK955`, and `6E502`.
2. Evaluates severe thunderstorm & 44 kt crosswind gusts at DEL.
3. Flags the overlapping gate slot conflict between `AI101` and `UK955` on Gate `T3-G12` and recommends a verified compatible alternative.
4. Flags **Capt. Arjun Mehta (`CP-101`)** breaching the 14.0h duty-time limit and recommends compliant standby **Capt. Vikram Nair (`CP-205`)** while excluding `CP-209` (rest violation) and `FO-411` (unqualified).
5. Identifies 3 at-risk connecting baggage items (`BG-88201`, `BG-88202`, `BG-88203`).
6. Drafts empathetic passenger advisories pending human approval.
7. Generates a structured 10-section Recovery Plan (PDF exportable) and logs every step in Audit Logs (CSV/JSON exportable).

## Key Safety Guarantees
- Gate assignment endpoint (`POST /api/gates/{gate_number}/assign`) rejects incompatible aircraft, maintenance gates, or overlapping turnaround slots with `HTTP 409` and writes an audit event.
- Crew assignment endpoint (`POST /api/crew/{crew_id}/assign`) rejects duty-time breaches, insufficient rest, unqualified status, or aircraft type-rating mismatches with `HTTP 409` and writes an audit event.
- Passenger notifications and recovery-plan actions require explicit human approval before execution/dispatch.
