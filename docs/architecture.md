# Architecture

The frontend is a React/Vite application communicating with a FastAPI backend. Azure DevOps and Groq credentials remain backend-only.

Azure DevOps is the source of truth for projects, pipeline definitions, runs, timelines, and logs. Temporary incidents and analyses use bounded TTL caches in one backend process. Repository interfaces are separated so a database can be added later without redesigning the frontend or Azure DevOps integrations.

Real-time updates use `/api/v1/ws/events`. Webhooks receive Azure DevOps events at `/api/v1/webhooks/azure-devops`; polling is available as a fallback.
