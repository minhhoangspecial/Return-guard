"""Google Gemini client wrapper with transient-overload retries and fallback models."""
import time

from google import genai
from google.genai import errors

from app.core.config import settings

RETRY_DELAYS_SECONDS = (0, 2, 5, 10)
TRANSIENT_ERROR_CODES = (500, 503)

_client: genai.Client | None = None


def get_gemini_client() -> genai.Client:
    """Lazily construct and cache the Gemini SDK client."""
    global _client
    if _client is None:
        _client = genai.Client(api_key=settings.require_gemini_api_key())
    return _client


def _candidate_models() -> list[str]:
    return [settings.gemini_model, *settings.gemini_fallback_models]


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
