from typing import TypeVar

from google import genai
from google.genai import types

from pydantic import BaseModel

from app.core.config import settings


T = TypeVar("T", bound=BaseModel)


class LLMServiceError(Exception):
    pass


def generate_structured(
    prompt: str,
    schema: type[T]
) -> T:

    if not settings.GEMINI_API_KEY:

        raise LLMServiceError(
            "Gemini API key is not configured"
        )

    try:

        with genai.Client(
            api_key=settings.GEMINI_API_KEY,

            http_options=types.HttpOptions(
                timeout=60000
            )
        ) as client:

            response = client.models.generate_content(

                model=settings.GEMINI_MODEL,

                contents=prompt,

                config=types.GenerateContentConfig(

                    temperature=0.1,

                    response_mime_type=(
                        "application/json"
                    ),

                    response_json_schema=(
                        schema.model_json_schema()
                    )
                )
            )

        if not response.text:

            raise LLMServiceError(
                "Gemini returned an empty response"
            )

        return schema.model_validate_json(
            response.text
        )

    except LLMServiceError:
        raise

    except Exception as exc:

        raise LLMServiceError(
            f"Structured generation failed: "
            f"{type(exc).__name__}"
        ) from exc