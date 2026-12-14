"""Receipt image validation and Gemini OCR extraction."""
from fastapi import HTTPException, UploadFile
from google.genai import types

from app.clients.gemini_client import generate_content_with_retry
from app.core.config import ALLOWED_IMAGE_TYPES, MAX_CONTENT_LENGTH, MAX_UPLOAD_BYTES
from app.core.errors import describe_external_error
from app.prompts.scan_prompts import RECEIPT_SCAN_PROMPT
from app.services.usage_service import enforce_daily_ai_cap
from app.utils.json_utils import extract_json_object


def validate_content_length(content_length_header: str | None) -> None:
    """Reject oversized requests before reading the upload body into memory."""
    if int(content_length_header or 0) > MAX_CONTENT_LENGTH:
        raise HTTPException(413, "Image is too large (max 5 MB).")


def validate_upload_mime_type(content_type: str | None) -> str:
    """Ensure the uploaded file is a supported raster image format."""
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise HTTPException(415, "Only JPG, PNG, WebP or GIF images are supported.")
    return content_type


def read_validated_image_bytes(file: UploadFile) -> bytes:
    """Read upload bytes and enforce the strict maximum byte size."""
    data = file.file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        raise HTTPException(413, "Image is too large (max 5 MB).")
    return data


def scan_receipt_image(file: UploadFile, content_length_header: str | None = None) -> dict:
    """Validate an uploaded receipt image and extract structured purchase fields via Gemini."""
    mime_type = validate_upload_mime_type(file.content_type)
    validate_content_length(content_length_header)
    image_bytes = read_validated_image_bytes(file)

    enforce_daily_ai_cap()
    try:
        response = generate_content_with_retry(
            contents=[types.Part.from_bytes(data=image_bytes, mime_type=mime_type), RECEIPT_SCAN_PROMPT],
            config=types.GenerateContentConfig(response_mime_type="application/json"),
        )
        return extract_json_object(response.text or "")
    except Exception as exc:
        raise HTTPException(502, f"Could not read the receipt: {describe_external_error(exc)}")
