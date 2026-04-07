"""
Shared utility functions for PolyGlot AI.
"""

import os
import time
import requests
import pathlib
from typing import Any


APP_DIR = pathlib.Path.home() / ".polyglot_ai"
MODELS_DIR = APP_DIR / "models"
DB_PATH = APP_DIR / "history.db"
SETUP_FLAG = APP_DIR / "setup_complete"


def ensure_app_dirs():
    """Create all required app directories."""
    APP_DIR.mkdir(parents=True, exist_ok=True)
    MODELS_DIR.mkdir(parents=True, exist_ok=True)


def check_internet(timeout: int = 3) -> bool:
    """Check if internet is available."""
    try:
        requests.get("https://www.google.com", timeout=timeout)
        return True
    except Exception:
        return False


def chunk_text(text: str, max_chars: int = 4500) -> list[str]:
    """
    Split text into chunks of at most max_chars characters,
    splitting on sentence boundaries where possible.
    """
    if len(text) <= max_chars:
        return [text]

    chunks = []
    while text:
        if len(text) <= max_chars:
            chunks.append(text)
            break
        # Try to find a sentence boundary
        split_at = max_chars
        for sep in [". ", "! ", "? ", "\n", " "]:
            idx = text.rfind(sep, 0, max_chars)
            if idx != -1:
                split_at = idx + len(sep)
                break
        chunks.append(text[:split_at].strip())
        text = text[split_at:].strip()
    return chunks


def retry(func, retries: int = 3, delay: float = 1.0, *args, **kwargs) -> Any:
    """Call func with retries on exception."""
    last_exc = None
    for attempt in range(retries):
        try:
            return func(*args, **kwargs)
        except Exception as exc:
            last_exc = exc
            if attempt < retries - 1:
                time.sleep(delay)
    raise last_exc


def remove_contractions(text: str) -> str:
    """Expand common English contractions for formal tone."""
    contractions = {
        "won't": "will not",
        "can't": "cannot",
        "don't": "do not",
        "doesn't": "does not",
        "didn't": "did not",
        "I'm": "I am",
        "I've": "I have",
        "I'll": "I will",
        "I'd": "I would",
        "you're": "you are",
        "you've": "you have",
        "you'll": "you will",
        "you'd": "you would",
        "he's": "he is",
        "she's": "she is",
        "it's": "it is",
        "we're": "we are",
        "we've": "we have",
        "we'll": "we will",
        "they're": "they are",
        "they've": "they have",
        "they'll": "they will",
        "isn't": "is not",
        "aren't": "are not",
        "wasn't": "was not",
        "weren't": "were not",
        "haven't": "have not",
        "hasn't": "has not",
        "hadn't": "had not",
        "wouldn't": "would not",
        "shouldn't": "should not",
        "couldn't": "could not",
        "mightn't": "might not",
        "mustn't": "must not",
        "let's": "let us",
        "that's": "that is",
        "there's": "there is",
        "here's": "here is",
        "what's": "what is",
        "who's": "who is",
        "how's": "how is",
    }
    for contraction, expansion in contractions.items():
        text = text.replace(contraction, expansion)
        text = text.replace(contraction.lower(), expansion.lower())
    return text


def make_formal(text: str) -> str:
    """Apply formal tone transformations to English text."""
    text = remove_contractions(text)
    # Add formal salutation if looks like a message
    return text


def make_casual(text: str) -> str:
    """Apply casual tone — shorten common phrases."""
    casual_map = {
        "I would like to": "I'd like to",
        "I am going to": "I'm gonna",
        "Do not": "Don't",
        "Cannot": "Can't",
        "will not": "won't",
        "I am": "I'm",
        "you are": "you're",
    }
    for formal, casual in casual_map.items():
        text = text.replace(formal, casual)
        text = text.replace(formal.lower(), casual.lower())
    return text


def truncate(text: str, max_len: int = 100) -> str:
    if len(text) <= max_len:
        return text
    return text[:max_len] + "…"


def format_timestamp(ts: str) -> str:
    """Pretty-format a SQLite timestamp string."""
    try:
        from datetime import datetime
        dt = datetime.fromisoformat(ts)
        return dt.strftime("%b %d, %Y %I:%M %p")
    except Exception:
        return ts
