"""
Word explanation, pronunciation coach, and cultural context notes.
"""

import re
import random

# ── NLTK setup ────────────────────────────────────────────────────────────
_nltk_available = False
try:
    import nltk
    for _corpus in ["wordnet", "punkt", "averaged_perceptron_tagger",
                    "averaged_perceptron_tagger_eng", "punkt_tab"]:
        try:
            nltk.download(_corpus, quiet=True)
        except Exception:
            pass
    from nltk.corpus import wordnet as wn
    _nltk_available = True
except ImportError:
    pass

# ── Rich example templates by POS ────────────────────────────────────────
EXAMPLE_TEMPLATES = {
    "noun": [
        "The {word} was unlike anything she had ever seen before.",
        "He carefully examined the {word} and noticed something unusual.",
        "Without the {word}, the entire plan would fall apart.",
        "She spent years mastering the concept of {word}.",
        "The discovery of the {word} changed everything.",
        "People often underestimate the importance of {word}.",
        "His deep understanding of {word} set him apart from the rest.",
    ],
    "verb": [
        "She decided to {word} despite everyone's doubts.",
        "Every morning, he would {word} before starting his day.",
        "They had no choice but to {word} as fast as possible.",
        "The team worked together to {word} the problem efficiently.",
        "It takes practice and patience to {word} correctly.",
        "He taught her how to {word} without making mistakes.",
        "The ability to {word} well is a rare skill.",
    ],
    "adjective": [
        "The {word} sunset left everyone speechless.",
        "Her {word} attitude inspired everyone around her.",
        "It was the most {word} experience of his entire life.",
        "The {word} solution surprised even the experts.",
        "Finding something truly {word} is harder than it looks.",
        "She wore a {word} smile that put everyone at ease.",
        "The {word} results exceeded all expectations.",
    ],
    "adverb": [
        "She {word} finished the task before the deadline.",
        "He spoke {word}, making sure everyone could follow.",
        "The team {word} adapted to the changing situation.",
        "She {word} realized the mistake she had made.",
        "He {word} completed what others thought impossible.",
    ],
    "default": [
        "Understanding '{word}' deeply can change your perspective.",
        "The concept of '{word}' appears across many fields of study.",
        "'{word}' is often used when precision and clarity matter most.",
        "Many people encounter '{word}' but few truly understand it.",
        "The correct use of '{word}' demonstrates strong command of language.",
        "'{word}' carries a meaning that goes beyond its simple definition.",
        "Mastering '{word}' takes time, but the effort is always worth it.",
    ],
}

_POS_CODE_MAP = {
    "n": "noun",
    "v": "verb",
    "a": "adjective",
    "s": "adjective",
    "r": "adverb",
}


def get_word_explanation(word: str) -> dict:
    """
    Full word explanation: definitions, POS, synonyms, antonyms, rich examples.
    Replaces the old explain_word().
    """
    word_clean = word.strip().lower()
    result = {
        "word": word,
        "found": False,
        "definitions": [],
        "pos": "word",
        "synonyms": [],
        "antonyms": [],
        "examples": [],
        "available": True,
    }

    if not word_clean:
        result["available"] = False
        return result

    if not _nltk_available:
        result["definitions"] = [
            f"NLTK is not installed — install it with: pip install nltk"
        ]
        result["examples"] = _build_template_examples(word_clean, "default")
        return result

    synsets = wn.synsets(word_clean)

    if synsets:
        result["found"] = True
        pos_code = synsets[0].pos()
        result["pos"] = _POS_CODE_MAP.get(pos_code, "word")

        # Up to 3 definitions from different synsets
        defs_seen = set()
        for syn in synsets[:4]:
            d = syn.definition()
            if d and d not in defs_seen:
                defs_seen.add(d)
                result["definitions"].append(d.capitalize())
            if len(result["definitions"]) >= 3:
                break

        # Synonyms + antonyms
        synonyms, antonyms = set(), set()
        for syn in synsets[:4]:
            for lemma in syn.lemmas():
                name = lemma.name().replace("_", " ")
                if name.lower() != word_clean:
                    synonyms.add(name)
                for ant in lemma.antonyms():
                    antonyms.add(ant.name().replace("_", " "))
        result["synonyms"] = list(synonyms)[:6]
        result["antonyms"] = list(antonyms)[:4]

        # Real WordNet examples first, then fill with rich templates
        real_examples = []
        for syn in synsets[:4]:
            for ex in syn.examples():
                if word_clean in ex.lower() and ex not in real_examples:
                    real_examples.append(ex.capitalize())

        template_examples = _build_template_examples(word_clean, result["pos"])
        combined = real_examples[:2] + template_examples
        result["examples"] = combined[:4]

    else:
        result["found"] = False
        result["pos"] = "word"
        result["definitions"] = [
            f"'{word}' may be a proper noun, technical term, or a word from "
            "another language. Try translating it to explore its meaning."
        ]
        result["examples"] = _build_template_examples(word_clean, "default")

    return result


def _build_template_examples(word: str, pos: str) -> list:
    templates = EXAMPLE_TEMPLATES.get(pos, EXAMPLE_TEMPLATES["default"]).copy()
    random.shuffle(templates)
    return [t.format(word=word) for t in templates[:4]]


# ── Legacy alias used by old main.py ─────────────────────────────────────
def explain_word(text: str) -> dict:
    return get_word_explanation(text)


def is_explainable(text: str) -> bool:
    """True only for a single word (no spaces)."""
    t = text.strip()
    return bool(t) and " " not in t


# ── PRONUNCIATION COACH ───────────────────────────────────────────────────

_HINDI_MAP = {
    "अ": "a",  "आ": "aa", "इ": "i",  "ई": "ee", "उ": "u",  "ऊ": "oo",
    "ए": "e",  "ऐ": "ai", "ओ": "o",  "औ": "au",
    "क": "k",  "ख": "kh", "ग": "g",  "घ": "gh", "च": "ch", "छ": "chh",
    "ज": "j",  "झ": "jh", "ट": "t",  "ठ": "th", "ड": "d",  "ढ": "dh",
    "त": "t",  "थ": "th", "द": "d",  "ध": "dh", "न": "n",  "प": "p",
    "फ": "ph", "ब": "b",  "भ": "bh", "म": "m",  "य": "y",  "र": "r",
    "ल": "l",  "व": "v",  "श": "sh", "ष": "sh", "स": "s",  "ह": "h",
    "ं": "n",  "ः": "h",
    "ा": "aa", "ि": "i",  "ी": "ee", "ु": "u",  "ू": "oo", "े": "e",
    "ै": "ai", "ो": "o",  "ौ": "au", "्": "",
}

_LANG_TIPS = {
    "ja":    "Pronunciation tip: Japanese is read left-to-right; each character = one syllable",
    "zh-cn": "Pronunciation tip: Use pinyin — tones: 1st=flat, 2nd=rising, 3rd=dip, 4th=falling",
    "zh-tw": "Pronunciation tip: Traditional Chinese uses the same tones as Simplified (pinyin-based)",
    "ar":    "Pronunciation tip: Arabic is read right-to-left; emphasis usually on second-to-last syllable",
    "ko":    "Pronunciation tip: Korean syllables are grouped in blocks, read left-to-right, top-to-bottom",
    "ru":    "Pronunciation tip: 'р' = rolled R, 'ы' = sound between 'i' and 'u', stress varies by word",
    "el":    "Pronunciation tip: Greek is largely phonetic — each letter has one consistent sound",
    "th":    "Pronunciation tip: Thai has 5 tones; marks above consonants change meaning significantly",
    "he":    "Pronunciation tip: Hebrew is read right-to-left; vowels are often omitted in writing",
    "fa":    "Pronunciation tip: Persian (Farsi) is read right-to-left; 'gh' is a guttural sound",
}


def get_pronunciation(text: str, lang_code: str) -> str:
    """
    Generate a romanized pronunciation guide for the translated text.
    Works best for Devanagari (Hindi/Marathi/Nepali); gives tips for others.
    """
    if not text or not text.strip():
        return ""

    if lang_code in ("hi", "mr", "ne"):
        romanized = "".join(_HINDI_MAP.get(ch, ch) for ch in text)
        romanized = re.sub(r"\s+", " ", romanized).strip()
        # Only return if meaningfully different from original
        if romanized and romanized != text:
            return romanized
        return ""

    return _LANG_TIPS.get(lang_code, "")


# ── CULTURAL CONTEXT NOTES ────────────────────────────────────────────────

_CULTURAL_NOTES: dict = {
    ("hi",    "namaste"):  "🙏 'Namaste' is both greeting and respect — it literally means 'I bow to the divine in you'. Accompanied by pressing palms together.",
    ("hi",    "aap"):      "🇮🇳 'Aap' is the respectful 'you' in Hindi. Using 'tu' with elders or strangers is considered disrespectful.",
    ("hi",    "namastey"): "🙏 'Namaste/Namasté' — the same respectful greeting, palms pressed together, slight bow.",
    ("ja",    "thank"):    "🇯🇵 Japanese has many thank-you levels. 'Arigatou' is casual; 'Arigatou gozaimasu' is polite. Bow while saying it.",
    ("ja",    "sorry"):    "🇯🇵 Japan has layered apologies: 'Sumimasen' = light sorry/excuse me; 'Moushiwake gozaimasen' = deep formal apology.",
    ("ar",    "hello"):    "🌙 'As-salamu alaykum' means 'Peace be upon you'. Proper response: 'Wa alaykum as-salam'. Used by Muslims worldwide.",
    ("zh-cn", "hello"):    "🀄 'Nǐ hǎo' is standard Mandarin. In business, 'Nín hǎo' is more respectful. Age and rank affect how you greet.",
    ("ko",    "hello"):    "🇰🇷 Koreans bow when greeting — deeper bow = more respect. '안녕하세요' is polite; '안녕' is casual for close friends.",
    ("fr",    "vous"):     "🇫🇷 French has formal 'vous' and informal 'tu'. Using 'tu' with a stranger is rude — always start with 'vous'.",
    ("fr",    "hello"):    "🇫🇷 'Bonjour' is used until evening; 'Bonsoir' after ~6 pm. 'Salut' is casual only for friends.",
    ("de",    "sie"):      "🇩🇪 German 'Sie' (capital S) is formal 'you' vs casual 'du'. Germans maintain formal address longer than most cultures.",
    ("th",    "hello"):    "🇹🇭 Thais greet with 'Wai' — pressing palms together near the face and bowing. Higher hands = more respect.",
    ("in",    "hello"):    "🇮🇩 In Indonesian culture, greetings vary by time: 'Selamat pagi' (morning), 'Selamat siang' (midday), 'Selamat malam' (evening).",
}


def get_cultural_note(target_lang: str, original_text: str) -> str:
    """Return a cultural context tip if one exists for the lang/keyword pair."""
    text_lower = original_text.lower()
    for (lang, keyword), note in _CULTURAL_NOTES.items():
        if lang == target_lang and keyword in text_lower:
            return note
    return ""
