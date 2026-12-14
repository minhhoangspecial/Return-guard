"""Receipt image validation and Gemini OCR extraction."""
from app.clients.gemini_client import generate_json_from_image
from app.core.config import ALLOWED_IMAGE_TYPES, MAX_CONTENT_LENGTH, MAX_UPLOAD_BYTES
from app.core.errors import (
    AppError,
    ExternalServiceError,
    PayloadTooLargeError,
    UnsupportedMediaError,
    ValidationError,
    describe_external_error,
)
from app.prompts.scan_prompts import RECEIPT_SCAN_PROMPT
from app.services.usage_service import enforce_daily_ai_cap
from app.utils.json_utils import extract_json_object


def validate_content_length(content_length_header: str | None) -> None:
    """Reject oversized requests before reading the upload body into memory."""
    if not content_length_header:
        return
    try:
        content_length = int(content_length_header)
    except ValueError:
        return
    if content_length > MAX_CONTENT_LENGTH:
        raise PayloadTooLargeError("Image is too large (max 5 MB).")


def validate_upload_mime_type(content_type: str | None) -> str:
    """Ensure the uploaded file is a supported raster image format."""
    if content_type not in ALLOWED_IMAGE_TYPES:
        raise UnsupportedMediaError("Only JPG, PNG, WebP or GIF images are supported.")
    return content_type


def validate_upload_metadata(content_type: str | None, content_length_header: str | None = None) -> str:
    """Validate upload MIME type and optional Content-Length header before reading bytes."""
    mime_type = validate_upload_mime_type(content_type)
    validate_content_length(content_length_header)
    return mime_type


def validate_image_bytes(image_bytes: bytes) -> bytes:
    """Enforce non-empty upload content and the strict maximum byte size."""
    if not image_bytes:
        raise ValidationError("Uploaded image is empty.")
    if len(image_bytes) > MAX_UPLOAD_BYTES:
        raise PayloadTooLargeError("Image is too large (max 5 MB).")
    return image_bytes


def scan_receipt_image(
    image_bytes: bytes,
    content_type: str | None,
    content_length_header: str | None = None,
) -> dict:
    """Validate receipt image bytes and extract structured purchase fields via Gemini."""
    mime_type = validate_upload_metadata(content_type, content_length_header)
    validated_bytes = validate_image_bytes(image_bytes)

    enforce_daily_ai_cap()
    try:
        raw_text = generate_json_from_image(validated_bytes, mime_type, RECEIPT_SCAN_PROMPT)
        return extract_json_object(raw_text)
    except AppError:
        raise
    except Exception as exc:
        raise ExternalServiceError(f"Could not read the receipt: {describe_external_error(exc)}") from exc
