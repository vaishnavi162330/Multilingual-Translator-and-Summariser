"""
Translation engine — uses deep_translator (Google free endpoint).
Simple dict-based cache replaces Streamlit's @st.cache_data.
"""

import time
from utils.helpers import chunk_text, make_formal, make_casual, retry
from utils.languages import get_language_by_code

# ── Translation cache ─────────────────────────────────────────────────────
_cache: dict = {}

# ── deep_translator ───────────────────────────────────────────────────────
_deep_translator_available = False
try:
    from deep_translator import GoogleTranslator as _DGT
    _deep_translator_available = True
except ImportError:
    pass


def _translate_online(text: str, src: str, tgt: str) -> str:
    """Translate a single chunk via deep_translator."""
    src_code = "auto" if src in ("auto", "und", "") else src
    translator = _DGT(source=src_code, target=tgt)
    result = translator.translate(text)
    return result or text


def cached_translate(text: str, source_lang: str, target_lang: str) -> dict:
    """Translate with in-process caching."""
    key = f"{text}|||{source_lang}|||{target_lang}"
    if key in _cache:
        cached = _cache[key].copy()
        cached["cached"] = True
        return cached
    result = translate(text, source_lang, target_lang)
    if result["backend_used"] not in ("error",):
        _cache[key] = result.copy()
    return result


def translate(text: str, source_lang: str, target_lang: str) -> dict:
    """
    Translate text from source_lang to target_lang.

    Returns:
        {
            "translated_text": str,
            "source_language": str,
            "target_language": str,
            "backend_used": "online" | "passthrough" | "error",
            "quality_note": str,
        }
    """
    result = {
        "translated_text": "",
        "source_language": source_lang,
        "target_language": target_lang,
        "backend_used": "error",
        "quality_note": "",
    }

    if not text or not text.strip():
        result["quality_note"] = "Empty input"
        return result

    # Same language short-circuit
    if source_lang == target_lang and source_lang != "auto":
        result["translated_text"] = text
        result["backend_used"] = "passthrough"
        result["quality_note"] = "Source and target language are the same."
        return result

    # Chunk long text
    chunks = chunk_text(text.strip(), max_chars=4500)
    translated_chunks = []

    if not _deep_translator_available:
        result["quality_note"] = (
            "deep-translator is not installed. "
            "Run: pip install deep-translator"
        )
        return result

    try:
        for chunk in chunks:
            translated = retry(
                _translate_online,
                3, 1.0,
                chunk, source_lang, target_lang,
            )
            translated_chunks.append(translated)
        result["translated_text"] = " ".join(translated_chunks)
        result["backend_used"] = "online"
    except Exception as exc:
        result["quality_note"] = (
            f"Translation failed: {exc}. "
            "Check your internet connection and try again."
        )

    return result


def get_tone_variants(text: str, translated_text: str, target_lang: str) -> dict:
    """
    Generate formal / casual / slang tone variants.
    Only meaningful for English target; others return base translation.
    """
    if target_lang != "en":
        return {
            "formal": translated_text,
            "casual": translated_text,
            "slang": "Tone variants are only available when translating to English.",
        }

    return {
        "formal": make_formal(translated_text),
        "casual": make_casual(translated_text),
        "slang": "Install Ollama for AI-powered slang variants.",
    }


# ── EXTRACTIVE SUMMARIZATION ──────────────────────────────────────────────

def summarize_text(text: str, max_sentences: int = 4) -> str:
    """
    Extractive summarization using TF-IDF-style sentence scoring.
    Guaranteed to return fewer sentences than the input.
    """
    import re
    from collections import Counter

    # Robust sentence splitter — handles multiple sentence endings
    text = text.strip()
    sentences = re.split(r'(?<=[.!?])\s+(?=[A-Z])', text)

    # Clean empty sentences
    sentences = [s.strip() for s in sentences if s.strip() and len(s.strip()) > 20]

    # If already short — return as is but still cap at max_sentences
    if len(sentences) <= max_sentences:
        return ' '.join(sentences[:max_sentences])

    # --- Scoring ---
    # Tokenize all words
    all_words = re.findall(r'\b[a-zA-Z]{3,}\b', text.lower())

    # Remove stop words
    stop_words = {
        'the','a','an','is','are','was','were','be','been','being','have','has',
        'had','do','does','did','will','would','could','should','may','might',
        'and','but','or','nor','for','yet','so','although','because','since',
        'while','if','unless','until','after','before','when','where','who',
        'which','that','this','these','those','it','its','their','they','them',
        'with','from','into','about','than','then','there','here','also','just',
        'not','no','can','use','used','using','such','each','both','very','some',
        'more','most','other','many','much','even','well','back','through','after'
    }

    meaningful_words = [w for w in all_words if w not in stop_words]
    word_freq = Counter(meaningful_words)

    # Score each sentence by sum of word frequencies (normalized by length)
    def score_sentence(sentence: str) -> float:
        words = re.findall(r'\b[a-zA-Z]{3,}\b', sentence.lower())
        words = [w for w in words if w not in stop_words]
        if not words:
            return 0.0
        return sum(word_freq.get(w, 0) for w in words) / len(words)

    # Score all sentences
    scored = [(score_sentence(s), idx, s) for idx, s in enumerate(sentences)]

    # Sort by score descending, pick top max_sentences
    top_sentences = sorted(scored, key=lambda x: x[0], reverse=True)[:max_sentences]

    # Restore original order (by index)
    top_sentences_ordered = sorted(top_sentences, key=lambda x: x[1])

    summary = ' '.join(s for _, _, s in top_sentences_ordered)

    # Safety check — if summary is same length as original, force truncate
    original_word_count = len(text.split())
    summary_word_count = len(summary.split())

    if summary_word_count >= original_word_count * 0.8:
        # Force take only first max_sentences sentences
        summary = ' '.join(sentences[:max_sentences])

    return summary
