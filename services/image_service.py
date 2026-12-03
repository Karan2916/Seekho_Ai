"""Upload validation and safe, in-memory image handling."""

from io import BytesIO

from PIL import Image, UnidentifiedImageError

MAX_IMAGE_BYTES = 8 * 1024 * 1024
ALLOWED_FORMATS = {"JPEG", "PNG"}


class ImageValidationError(ValueError):
    pass


def validate_image(data: bytes, filename: str = "upload") -> tuple[str, tuple[int, int]]:
    if not data:
        raise ImageValidationError("Choose an image before continuing.")
    if len(data) > MAX_IMAGE_BYTES:
        raise ImageValidationError("Images must be 8 MB or smaller.")
    try:
        with Image.open(BytesIO(data)) as image:
            image.verify()
        with Image.open(BytesIO(data)) as image:
            image_format = image.format or ""
            dimensions = image.size
    except (UnidentifiedImageError, OSError, ValueError) as exc:
        raise ImageValidationError("That file isn't a readable JPG or PNG image.") from exc
    if image_format not in ALLOWED_FORMATS:
        raise ImageValidationError("Please upload a JPG, JPEG, or PNG image.")
    if dimensions[0] > 8000 or dimensions[1] > 8000:
        raise ImageValidationError("This image is too large to process; resize it and try again.")
    return image_format, dimensions
