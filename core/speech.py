"""
Text-to-Speech engine.
Primary  : gTTS (Google TTS — needs internet)
Fallback : pyttsx3 (system voices — offline)
"""

import io
import tempfile
import os
from utils.languages import get_supported_tts_languages, code_to_gtts_lang

# ---------------------------------------------------------------------------
# Check library availability
# ---------------------------------------------------------------------------
_gtts_available = False
try:
    from gtts import gTTS
    _gtts_available = True
except ImportError:
    pass

_pyttsx3_available = False
try:
    import pyttsx3 as _pyttsx3_mod
    _pyttsx3_available = True
except ImportError:
    pass


def _gtts_speak(text: str, lang_code: str) -> bytes:
    """Generate audio bytes using gTTS."""
    gtts_code = code_to_gtts_lang(lang_code)
    tts = gTTS(text=text, lang=gtts_code, slow=False)
    buf = io.BytesIO()
    tts.write_to_fp(buf)
    buf.seek(0)
    return buf.read()


def _pyttsx3_speak(text: str) -> bytes:
    """Generate audio bytes using pyttsx3 (system voices, offline)."""
    engine = _pyttsx3_mod.init()
    with tempfile.NamedTemporaryFile(suffix=".mp3", delete=False) as tmp:
        tmp_path = tmp.name
    try:
        engine.save_to_file(text, tmp_path)
        engine.runAndWait()
        with open(tmp_path, "rb") as f:
            return f.read()
    finally:
        try:
            os.unlink(tmp_path)
        except Exception:
            pass
        try:
            engine.stop()
        except Exception:
            pass


def generate_speech(text: str, lang_code: str) -> dict:
    """
    Generate speech for the given text and language.

    Returns:
        {
            "audio_bytes": bytes | None,
            "format": "mp3",
            "backend": str,
            "error": str | None,
            "fallback_lang": bool,
        }
    """
    result = {
        "audio_bytes": None,
        "format": "mp3",
        "backend": "none",
        "error": None,
        "fallback_lang": False,
    }

    if not text or not text.strip():
        result["error"] = "No text to speak."
        return result

    supported = get_supported_tts_languages()
    use_lang = lang_code

    if lang_code not in supported:
        use_lang = "en"
        result["fallback_lang"] = True
        result["error"] = (
            f"TTS is not supported for '{lang_code}'. "
            "Playing in English instead."
        )

    # --- Try gTTS first ---
    if _gtts_available:
        try:
            audio = _gtts_speak(text if not result["fallback_lang"] else text, use_lang)
            result["audio_bytes"] = audio
            result["backend"] = "gTTS (online)"
            return result
        except Exception as exc:
            result["error"] = f"gTTS failed: {exc}. Trying offline..."

    # --- Fallback: pyttsx3 ---
    if _pyttsx3_available:
        try:
            audio = _pyttsx3_speak(text)
            result["audio_bytes"] = audio
            result["backend"] = "pyttsx3 (offline)"
            if result["error"]:
                result["error"] += " Using offline TTS."
            else:
                result["error"] = None
            return result
        except Exception as exc2:
            result["error"] = f"Both TTS engines failed. Last error: {exc2}"
            return result

    result["error"] = (
        "Audio generation unavailable. "
        "Install gTTS (pip install gTTS) for online TTS "
        "or pyttsx3 (pip install pyttsx3) for offline TTS."
    )
    return result
