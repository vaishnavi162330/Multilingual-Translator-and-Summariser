"""
Image OCR — extract text from images using pytesseract + Pillow.
Gracefully handles missing Tesseract binary.
"""

import io

# ---------------------------------------------------------------------------
# Check Pillow
# ---------------------------------------------------------------------------
_pillow_available = False
try:
    from PIL import Image, ImageEnhance, ImageFilter
    _pillow_available = True
except ImportError:
    pass

# ---------------------------------------------------------------------------
# Check pytesseract
# ---------------------------------------------------------------------------
_tesseract_available = False
_tesseract_error_msg = ""
try:
    import pytesseract
    # Try a quick check to see if the binary is reachable
    pytesseract.get_tesseract_version()
    _tesseract_available = True
except Exception as exc:
    _tesseract_error_msg = str(exc)

TESSERACT_INSTALL_GUIDE = (
    "Tesseract OCR is not installed or not found in PATH.\n\n"
    "**Installation instructions:**\n"
    "- **Windows:** Download from https://github.com/UB-Mannheim/tesseract/wiki\n"
    "- **macOS:** `brew install tesseract`\n"
    "- **Ubuntu/Debian:** `sudo apt-get install tesseract-ocr`\n\n"
    "After installing, restart the app."
)


def _preprocess_image(img) -> "Image":
    """Convert to grayscale and increase contrast for better OCR."""
    img = img.convert("L")  # Grayscale
    enhancer = ImageEnhance.Contrast(img)
    img = enhancer.enhance(2.0)
    return img


def extract_text_from_image(image_bytes: bytes) -> dict:
    """
    Extract text from an image.

    Returns:
        {
            "text": str,
            "success": bool,
            "error": str | None,
        }
    """
    result = {"text": "", "success": False, "error": None}

    if not _pillow_available:
        result["error"] = "Pillow is not installed. Run: pip install Pillow"
        return result

    if not _tesseract_available:
        result["error"] = TESSERACT_INSTALL_GUIDE
        return result

    try:
        img = Image.open(io.BytesIO(image_bytes))
        img = _preprocess_image(img)
        text = pytesseract.image_to_string(img)
        result["text"] = text.strip()
        result["success"] = True
    except Exception as exc:
        result["error"] = f"OCR failed: {exc}"

    return result


def is_ocr_available() -> tuple[bool, str]:
    """Returns (available, error_message)."""
    if not _pillow_available:
        return False, "Pillow not installed."
    if not _tesseract_available:
        return False, TESSERACT_INSTALL_GUIDE
    return True, ""
