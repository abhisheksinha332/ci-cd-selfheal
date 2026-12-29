# Groq setup

Set `GROQ_API_KEY` and `GROQ_MODEL` only in the backend environment. Logs are sanitized before being sent to Groq. AI output is validated with Pydantic and never given command execution privileges.
