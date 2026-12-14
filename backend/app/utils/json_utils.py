"""JSON extraction helpers for LLM responses."""
import json


def extract_json_object(text: str) -> dict:
    """Locate and parse the outermost JSON object inside a raw text response."""
    start = text.find("{")
    end = text.rfind("}")
    if start < 0 or end < 0 or end < start:
        raise ValueError("No JSON found in the response")
    return json.loads(text[start : end + 1])
