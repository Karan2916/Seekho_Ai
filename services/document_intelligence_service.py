"""Optional Azure Document Intelligence Read OCR adapter."""

from io import BytesIO

from config.settings import Settings, settings


def read_handwriting(image_bytes: bytes, config: Settings = settings) -> str:
    """Return OCR text when configured; vision interpretation remains a separate step."""
    if not config.document_intelligence_ready:
        return ""
    try:
        from azure.ai.documentintelligence import DocumentIntelligenceClient
        from azure.core.credentials import AzureKeyCredential

        client = DocumentIntelligenceClient(
            endpoint=config.document_intelligence_endpoint,
            credential=AzureKeyCredential(config.document_intelligence_key),
        )
        poller = client.begin_analyze_document(
            "prebuilt-read",
            body=BytesIO(image_bytes),
            content_type="application/octet-stream",
        )
        result = poller.result(timeout=45)
        return str(getattr(result, "content", "") or "")
    except ImportError as exc:
        raise RuntimeError(
            "Document Intelligence adapter is unavailable. Install the project requirements."
        ) from exc
    except Exception as exc:
        raise RuntimeError(
            "Document OCR could not read this image. Check the Azure service configuration or continue without OCR."
        ) from exc
