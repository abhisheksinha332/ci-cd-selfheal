# AI CI/CD Self-Healing Platform

A full-stack, no-database platform for monitoring Azure DevOps pipelines, diagnosing failed runs with Groq, and requesting policy-controlled recovery.

## Quick start

### Demo mode

```powershell
docker compose up --build
```

Open `http://localhost:5173`. Docker Compose sets demo mode by default, so no Azure DevOps or Groq credentials are required.

### Local development

```powershell
cd frontend
npm install
npm run dev
```

In another terminal:

```powershell
cd backend
py -3 -m pip install -r requirements.txt
copy .env.example .env
py -3 -m uvicorn app.main:app --reload --host 0.0.0.0 --port 8000
```

Set `DEMO_MODE=true` for demo data or configure live Azure DevOps and Groq variables.

## Repository structure

- `frontend/` - React, Vite, routing, dashboard, charts, and API client
- `backend/` - FastAPI, Azure DevOps, Groq, monitoring, policy, and in-memory state
- `docs/` - architecture and operational documentation
- `docker-compose.yml` - frontend and backend containers only
- `infra/` and `azure-pipelines.yml` - Azure App Service infrastructure and Azure DevOps pipeline

## Live configuration

Configure `backend/.env` using `.env.example`. Never place Azure DevOps PAT or Groq keys in frontend variables.

The initial version uses in-memory state only. Backend restart clears incidents, analyses, approvals, and recoveries. Automatic recovery remains disabled.

## Azure deployment

See [Azure DevOps setup](docs/azure-devops-setup.md) for pipeline prerequisites and deployment instructions. The deployment defaults to demo mode and does not provide user authentication; protect both apps before using live credentials.
