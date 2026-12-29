import json
from typing import Any

from groq import AsyncGroq
from pydantic import ValidationError

from app.core.config import get_settings
from app.schemas.models import Analysis


class GroqService:
    async def analyze(self, context: str) -> Analysis:
        settings = get_settings()
        if not settings.groq_api_key:
            raise ValueError("Groq API key is not configured")

        client = AsyncGroq(api_key=settings.groq_api_key)
        prompt = (
            "Analyze the following sanitized CI/CD failure logs. "
            "Return only valid JSON with these fields: "
            "failure_category (string), root_cause (string), explanation (string), "
            "confidence (number from 0 to 1), "
            'evidence (array of objects like {"source": string, "message": string}), '
            'recommended_actions (array of objects like {"action_type": string, "description": string}), '
            "automation_candidate (boolean), verification_strategy (string)."
        )
        response = await client.chat.completions.create(
            model=settings.groq_model,
            messages=[
                {"role": "system", "content": prompt},
                {"role": "user", "content": context[:12000]},
            ],
            temperature=0.1,
            response_format={"type": "json_object"},
        )
        content = response.choices[0].message.content or ""
        try:
            payload: dict[str, Any] = json.loads(content)
            return Analysis.model_validate(payload)
        except (json.JSONDecodeError, ValidationError) as exc:
            raise ValueError(f"Groq returned an invalid analysis: {str(exc)[:500]}") from exc
