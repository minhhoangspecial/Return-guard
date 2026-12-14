"""Google Gemini client wrapper with transient-overload retries and fallback models."""
from dataclasses import dataclass
import time

from google import genai
from google.genai import errors, types

from app.core.config import get_settings

RETRY_DELAYS_SECONDS = (0, 2, 5, 10)
TRANSIENT_ERROR_CODES = (500, 503)

_client: genai.Client | None = None
_client_api_key: str | None = None


@dataclass(frozen=True)
class GroundedResponse:
    """Plain-Python representation of a Google-Search-grounded Gemini response."""

    text: str
    grounded: bool


def get_gemini_client() -> genai.Client:
    """Lazily construct and cache the Gemini SDK client for the active API key."""
    global _client, _client_api_key
    api_key = get_settings().require_gemini_api_key()
    if _client is None or _client_api_key != api_key:
        _client = genai.Client(api_key=api_key)
        _client_api_key = api_key
    return _client


def reset_gemini_client() -> None:
    """Clear the cached Gemini SDK client (useful for tests)."""
    global _client, _client_api_key
    _client = None
    _client_api_key = None


def _candidate_models() -> list[str]:
    current_settings = get_settings()
    return [current_settings.gemini_model, *current_settings.gemini_fallback_models]


def generate_content_with_retry(contents, config=None):
    """Call Gemini, retrying on 500/503 overloads and cycling through fallback models if configured."""
    client = get_gemini_client()
    last_error: Exception | None = None
    for model in _candidate_models():
        for delay in RETRY_DELAYS_SECONDS:
            if delay:
                time.sleep(delay)
            try:
                return client.models.generate_content(model=model, contents=contents, config=config)
            except errors.APIError as exc:
                last_error = exc
                if exc.code not in TRANSIENT_ERROR_CODES:
                    raise
    if last_error is not None:
        raise last_error
    raise RuntimeError("No Gemini models configured.")


def _has_grounding_chunks(response) -> bool:
    """Return True only when Gemini returned Google Search grounding chunks."""
    try:
        return bool(response.candidates[0].grounding_metadata.grounding_chunks)
    except Exception:
        return False


def generate_json_text(prompt: str) -> str:
    """Run a text-only Gemini JSON generation request and return the raw text."""
    response = generate_content_with_retry(
        contents=prompt,
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return response.text or ""


def generate_json_from_image(image_bytes: bytes, mime_type: str, prompt: str) -> str:
    """Run a multimodal Gemini JSON generation request from raw image bytes and a prompt."""
    response = generate_content_with_retry(
        contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime_type), prompt],
        config=types.GenerateContentConfig(response_mime_type="application/json"),
    )
    return response.text or ""


def generate_with_google_search(prompt: str) -> GroundedResponse:
    """Run a Gemini generation request grounded with Google Search."""
    response = generate_content_with_retry(
        contents=prompt,
        config=types.GenerateContentConfig(tools=[types.Tool(google_search=types.GoogleSearch())]),
    )
    return GroundedResponse(text=response.text or "", grounded=_has_grounding_chunks(response))
