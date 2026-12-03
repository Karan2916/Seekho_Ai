from io import BytesIO

import pytest
from PIL import Image

from services.image_service import ImageValidationError, MAX_IMAGE_BYTES, validate_image


def _image_bytes(image_format="PNG"):
    buffer = BytesIO()
    Image.new("RGB", (8, 8), "white").save(buffer, format=image_format)
    return buffer.getvalue()


def test_accepts_jpeg_and_png_images():
    assert validate_image(_image_bytes("PNG"))[0] == "PNG"
    assert validate_image(_image_bytes("JPEG"))[0] == "JPEG"


def test_rejects_non_image_and_oversized_upload():
    with pytest.raises(ImageValidationError):
        validate_image(b"not an image")
    with pytest.raises(ImageValidationError, match="8 MB"):
        validate_image(b"x" * (MAX_IMAGE_BYTES + 1), "large.png")
