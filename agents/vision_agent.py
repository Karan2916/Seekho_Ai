"""Vision agent: OCR plus vision-model interpretation with a validated response shape."""

from services.azure_ai_service import extract_handwriting
from services.document_intelligence_service import read_handwriting
from services.image_service import validate_image


def analyze_image(image_bytes: bytes, filename: str = "upload") -> dict:
    image_format, _ = validate_image(image_bytes, filename)
    ocr_text = read_handwriting(image_bytes)
    mime_type = "image/png" if image_format == "PNG" else "image/jpeg"
    result = extract_handwriting(image_bytes, ocr_text, image_mime=mime_type)
    if result.get("uncertain_regions") or any(
        float(step.get("confidence", 0.0)) < 0.72 for step in result.get("steps", [])
    ):
        result["requires_confirmation"] = True
    return result
