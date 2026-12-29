# Security

- Keep Azure DevOps PATs and Groq keys only in backend environment variables.
- Restrict CORS to `FRONTEND_ORIGIN`.
- Protect sensitive endpoints with deployment authentication.
- Sanitize logs before AI transfer and before dashboard display.
- Treat pipeline logs and webhook payloads as untrusted.
- Require manual approval for supported recovery actions.
- Do not enable unattended automatic recovery without durable external safeguards.
