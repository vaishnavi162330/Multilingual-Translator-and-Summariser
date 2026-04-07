"""
Language detection with Hinglish / Devanagari awareness, plus tone detection.
"""

import re
from utils.languages import get_language_by_code

# ── langdetect setup ──────────────────────────────────────────────────────
_langdetect_available = False
try:
    from langdetect import detect_langs
    from langdetect.lang_detect_exception import LangDetectException
    from langdetect import DetectorFactory
    DetectorFactory.seed = 42
    _langdetect_available = True
except ImportError:
    LangDetectException = Exception

# ── Devanagari pattern ────────────────────────────────────────────────────
DEVANAGARI_PATTERN = re.compile(r'[\u0900-\u097F]')

# ── Hinglish romanized markers ────────────────────────────────────────────
HINGLISH_MARKERS = {
    'aap', 'aapka', 'aapki', 'kese', 'kaise', 'ho', 'hain', 'hai', 'hoon',
    'mein', 'main', 'tum', 'tumhara', 'humara', 'unka', 'unki', 'yeh', 'yahan',
    'kya', 'kyun', 'kyunki', 'nahi', 'nahin', 'haan', 'accha', 'theek', 'bahut',
    'bilkul', 'shukriya', 'dhanyawad', 'namaste', 'kal', 'aaj', 'abhi', 'karo',
    'bolo', 'jana', 'karna', 'chahiye', 'chahta', 'chahti', 'bolna', 'sunna',
    'dekho', 'suno', 'jao', 'raho', 'khana', 'paani', 'ghar', 'bhai', 'dost',
    'yaar', 'bura', 'acha', 'thoda', 'zyada', 'matlab', 'samajh', 'pata',
    'beta', 'beti', 'maa', 'baap', 'baba', 'didi', 'bhaiya', 'ji', 'sahib',
    'kuch', 'sab', 'sirf', 'bas', 'phir', 'toh', 'lekin', 'aur', 'ya', 'par',
}

MARATHI_MARKERS = {
    'tumhi', 'mala', 'tula', 'tyala', 'tichi', 'tyachi', 'aahe', 'aahes',
    'nahi', 'hoy', 'ka', 'kay', 'kadhi', 'kuth', 'kon', 'mhanje', 'pan',
    'aani', 'jar', 'tar', 'mhanun', 'asa', 'tasa', 'itra', 'khup', 'thoda',
}


def _get_lang_info(code: str) -> dict:
    """Safely get language info with fallback."""
    try:
        info = get_language_by_code(code)
        return {
            "language_code": info["code"],
            "language_name": info["name"],
            "flag": info.get("flag", "🌐"),
            "confidence": 0.9,
            "error": None,
        }
    except Exception:
        return {
            "language_code": code,
            "language_name": code.upper(),
            "flag": "🌐",
            "confidence": 0.5,
            "error": None,
        }


def detect_language(text: str) -> dict:
    """
    Detect language with Hinglish/Devanagari awareness.

    Returns:
        {
            "language_code": str,
            "language_name": str,
            "flag": str,
            "confidence": float,
            "error": str | None,
        }
    """
    default = {
        "language_code": "en",
        "language_name": "English",
        "flag": "🇬🇧",
        "confidence": 0.5,
        "error": None,
    }

    if not text or not text.strip():
        default["error"] = "Empty input"
        return default

    text_clean = text.strip()

    # ── 1. Devanagari script — definitive check ───────────────────────────
    devanagari_chars = DEVANAGARI_PATTERN.findall(text_clean)
    if devanagari_chars:
        ratio = len(devanagari_chars) / max(len(text_clean), 1)
        if ratio > 0.3:
            result = _get_lang_info("hi")
            result["confidence"] = 0.97
            result["language_name"] = "Hindi"
            return result

    # ── 2. Hinglish / Marathi romanized marker scoring ────────────────────
    words = set(text_clean.lower().split())
    total_words = max(len(words), 1)

    hinglish_score = len(words & HINGLISH_MARKERS) / total_words
    marathi_score  = len(words & MARATHI_MARKERS)  / total_words

    if marathi_score > 0.25:
        result = _get_lang_info("mr")
        result["confidence"] = round(min(marathi_score + 0.5, 0.99), 2)
        result["language_name"] = "Marathi (Romanized)"
        return result

    if hinglish_score > 0.2:
        result = _get_lang_info("hi")
        result["confidence"] = round(min(hinglish_score + 0.5, 0.99), 2)
        result["language_name"] = "Hindi (Romanized)"
        return result

    # ── 3. langdetect fallback ────────────────────────────────────────────
    if not _langdetect_available:
        default["error"] = "langdetect not installed"
        return default

    try:
        results = detect_langs(text_clean)
        if not results:
            return default

        best = results[0]
        code = best.lang
        confidence = round(float(str(best.prob)), 4)

        # Override weak detections when Hinglish markers are present
        if confidence < 0.6 and hinglish_score > 0.1:
            result = _get_lang_info("hi")
            result["confidence"] = 0.7
            result["language_name"] = "Hindi (Romanized)"
            return result

        result = _get_lang_info(code)
        result["confidence"] = confidence
        return result

    except LangDetectException:
        return default
    except Exception as exc:
        default["error"] = str(exc)
        return default


def detect_language_code(text: str) -> str:
    return detect_language(text)["language_code"]


# ── TONE DETECTION ────────────────────────────────────────────────────────

_ANGRY_WORDS = {
    'hate', 'angry', 'furious', 'disgusting', 'terrible', 'awful', 'stupid',
    'idiot', 'worst', 'horrible', 'damn', 'hell', 'ridiculous', 'pathetic',
    'useless', 'never', 'sick', 'moron', 'rubbish', 'disgusted', 'outraged',
    'infuriating', 'unacceptable', 'absurd',
}
_SAD_WORDS = {
    'sad', 'miss', 'lonely', 'depressed', 'unhappy', 'cry', 'tears', 'grief',
    'sorry', 'unfortunate', 'hurt', 'pain', 'broken', 'lost', 'alone',
    'hopeless', 'scared', 'afraid', 'worried', 'miserable', 'heartbroken',
    'devastated', 'regret', 'disappointed',
}
_HAPPY_WORDS = {
    'happy', 'joy', 'excited', 'love', 'great', 'wonderful', 'amazing',
    'excellent', 'fantastic', 'thank', 'thanks', 'appreciate', 'brilliant',
    'awesome', 'perfect', 'celebrate', 'congratulations', 'glad', 'cheerful',
    'delighted', 'thrilled', 'overjoyed', 'blessed', 'grateful',
}
_QUESTION_WORDS = {
    'what', 'why', 'how', 'when', 'where', 'who', 'which',
    'kya', 'kaise', 'kyun', 'kab', 'kahan', 'kaun',
}
_FORMAL_WORDS = {
    'therefore', 'furthermore', 'however', 'regarding', 'pursuant',
    'hereby', 'whereas', 'accordingly', 'respectfully', 'sincerely',
    'enclosed', 'attached', 'reference', 'herewith', 'aforementioned',
}


def detect_tone(text: str) -> dict:
    """
    Rule-based tone detection — offline, no ML model.

    Returns: {"tone": str, "emoji": str, "label": str}
    """
    if not text or not text.strip():
        return {"tone": "neutral", "emoji": "😐", "label": "Neutral"}

    text_lower = text.lower()
    words = set(text_lower.split())

    scores = {
        "angry":       len(words & _ANGRY_WORDS) + text.count("!") * 0.3,
        "sad":         len(words & _SAD_WORDS),
        "positive":    len(words & _HAPPY_WORDS),
        "formal":      len(words & _FORMAL_WORDS),
        "questioning": (1 if "?" in text else 0) + len(words & _QUESTION_WORDS) * 0.5,
    }

    max_score = max(scores.values())

    if max_score == 0:
        return {"tone": "neutral", "emoji": "😐", "label": "Neutral"}

    if scores["angry"] == max_score and scores["angry"] >= 1:
        return {"tone": "angry", "emoji": "😠", "label": "Angry"}
    if scores["sad"] == max_score and scores["sad"] >= 1:
        return {"tone": "sad", "emoji": "😢", "label": "Sad"}
    if scores["positive"] == max_score and scores["positive"] >= 1:
        return {"tone": "positive", "emoji": "😊", "label": "Positive"}
    if scores["formal"] == max_score and scores["formal"] >= 1:
        return {"tone": "formal", "emoji": "🎩", "label": "Formal"}
    if scores["questioning"] == max_score and scores["questioning"] >= 0.5:
        return {"tone": "questioning", "emoji": "🤔", "label": "Questioning"}

    return {"tone": "neutral", "emoji": "😐", "label": "Neutral"}
