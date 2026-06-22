# FlagForge

FlagForge is a production-grade feature flag management platform. It allows engineering teams to decouple deployment from release, enabling them to test features in production, perform percentage-based rollouts, and target specific users via granular targeting rules without deploying new code.

## System Architecture

FlagForge consists of several tightly integrated components:

1. **Backend API (FastAPI)**: A high-performance Python backend managing all CRUD operations for organisations, projects, environments, and flags. It utilizes PostgreSQL for persistent storage.
2. **Real-time Evaluation Engine (Redis + WebSockets)**: The platform boasts a real-time update engine. When a flag configuration is changed in the dashboard, the backend publishes an event to Redis pub-sub. Active WebSocket connections (SDK clients and the dashboard) instantly receive this update, invalidating caches and applying the new rules in milliseconds.
3. **Frontend Dashboard (React + Zustand + React Query)**: A responsive, beautifully designed management interface allowing product managers and developers to effortlessly toggle flags, set up targeting rules, and view evaluation analytics.
4. **Analytics Pipeline (Celery)**: Flag evaluations performed by SDKs are logged asynchronously using Celery background workers to avoid blocking the fast-path evaluation loop.

## Prerequisites

To run FlagForge locally, ensure you have the following installed:
- [Docker](https://docs.docker.com/get-docker/) & Docker Compose
- [Node.js](https://nodejs.org/) (v18+) & `npm` (if running frontend separately)
- [Python 3.10+](https://www.python.org/) (if running backend separately)

## Running the Application Locally

The easiest way to run the entire stack is via Docker Compose. This automatically spins up PostgreSQL, Redis, the FastAPI backend, Celery workers, and the React frontend.

1. **Start the stack**:
   ```bash
   docker compose up --build -d
   ```

2. **Access the Application**:
   - **Frontend Dashboard**: `http://localhost:3000`
   - **Backend API & Swagger Docs**: `http://localhost:8000/api/v1/docs`

3. **Stop the stack**:
   ```bash
   docker compose down
   ```

### Running without Docker (Manual Setup)

If you prefer to run the components directly on your host machine (e.g., for development):

#### 1. Infrastructure Services
Ensure you have local instances of **PostgreSQL** and **Redis** running.
Update the `.env` file in the `backend/` directory with your connection URLs:
```env
DATABASE_URL=postgresql://user:pass@localhost:5432/flagforge
REDIS_URL=redis://localhost:6379/0
```

#### 2. Backend API & Workers
Open a terminal in the `backend` directory:
```bash
cd backend
python -m venv venv
# On Windows: venv\Scripts\activate
# On Mac/Linux: source venv/bin/activate
pip install -r requirements.txt

# Start the API server
uvicorn app.main:app --reload --port 8000

# In a separate terminal, start the Celery worker
celery -A app.workers.tasks worker --loglevel=info
```

#### 3. Frontend Dashboard
Open a terminal in the `frontend` directory:
```bash
cd frontend
npm install
npm run dev
```

## How to Test

### Backend Testing
The backend utilizes `pytest` for unit and integration testing. 

To run the backend test suite:
```bash
cd backend
# Make sure your virtual environment is activated
pytest -v
```

### Frontend Testing
The frontend utilizes `Vitest` and React Testing Library.

To run the frontend test suite:
```bash
cd frontend
npm run test
```

## Project Concepts

- **Organisation**: The top-level billing and isolation boundary. Users belong to an organisation.
- **Projects**: Groupings of feature flags (e.g., "Web App", "iOS App").
- **Environments**: Isolated stages within a project (e.g., "Production", "Staging"). Each environment has its own unique SDK key.
- **Flags**: The boolean toggles themselves.
- **Targeting Rules**: Granular rules evaluated against user attributes. E.g., `If user.email ends_with "@company.com", serve TRUE`.
- **Percentage Rollouts**: Deterministic hashing (using MurmurHash3) to gradually expose a feature to a percentage of the user base.

## Security & Auth
- The dashboard utilizes JWT (Access/Refresh tokens) for authentication.
- External SDKs communicate with the platform via `Bearer {SDK_KEY}` tokens, mapping requests directly to specific environments.

---

*FlagForge was crafted with ❤️ to empower developer agility.*