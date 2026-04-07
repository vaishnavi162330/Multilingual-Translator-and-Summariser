"""
Multilingual Translator — FastAPI Backend
Run: uvicorn main:app --reload
Open: http://localhost:8000
"""

import sys
import io
import pathlib
from typing import Optional

sys.path.insert(0, str(pathlib.Path(__file__).parent))

from fastapi import FastAPI, UploadFile, File, Form, HTTPException
from fastapi.staticfiles import StaticFiles
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, StreamingResponse
from pydantic import BaseModel

from utils.languages import LANGUAGES, get_language_by_code
from utils.helpers import ensure_app_dirs
from core.database import (
    init_db,
    save_translation, get_history, clear_history, export_csv,
    save_to_phrasebook, get_phrasebook, delete_from_phrasebook, export_phrasebook_csv,
)
from core.detector import detect_language, detect_tone
from core.translator import translate, cached_translate, get_tone_variants, summarize_text
from core.explainer import get_word_explanation, is_explainable, get_pronunciation, get_cultural_note
from core.speech import generate_speech
from core.document import translate_pdf, translate_docx, translate_txt

# ── App ───────────────────────────────────────────────────────────────────
app = FastAPI(title="Multilingual Translator", version="3.0.0")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

app.mount("/static", StaticFiles(directory="static"), name="static")


# ── Startup ───────────────────────────────────────────────────────────────
@app.on_event("startup")
async def startup_event():
    ensure_app_dirs()
    init_db()
    try:
        import nltk
        for corpus in [
            "wordnet", "averaged_perceptron_tagger",
            "averaged_perceptron_tagger_eng", "punkt", "punkt_tab",
        ]:
            nltk.download(corpus, quiet=True)
    except Exception:
        pass


# ── Root ──────────────────────────────────────────────────────────────────
@app.get("/")
async def root():
    return FileResponse("static/index.html")


# ── Languages ─────────────────────────────────────────────────────────────
@app.get("/api/languages")
async def api_languages():
    return LANGUAGES


# ── Detect language ───────────────────────────────────────────────────────
class DetectRequest(BaseModel):
    text: str


@app.post("/api/detect")
async def api_detect(req: DetectRequest):
    if not req.text.strip():
        return {"code": "auto", "name": "Unknown", "flag": "🌐", "confidence": 0.0}
    result = detect_language(req.text)
    return {
        "code":       result["language_code"],
        "name":       result["language_name"],
        "flag":       result.get("flag", "🌐"),
        "confidence": result["confidence"],
    }


# ── Detect tone ───────────────────────────────────────────────────────────
@app.post("/api/tone")
async def api_tone(data: dict):
    text = data.get("text", "")
    if not text.strip():
        return {"tone": "neutral", "emoji": "😐", "label": "Neutral"}
    return detect_tone(text)


# ── Translate ─────────────────────────────────────────────────────────────
class TranslateRequest(BaseModel):
    text: str
    source: str = "auto"
    target: str = "hi"
    tone:   str = "formal"


def _do_translate(text: str, source: str, target: str, tone: str) -> dict:
    """
    Internal translate helper used by multiple endpoints.
    Returns {"translated": str, "backend": str, "quality_note": str, "pronunciation": str}
    """
    result = cached_translate(text, source, target)

    if result["backend_used"] == "error":
        return {"error": result.get("quality_note") or "Translation failed."}

    translated = result["translated_text"]
    quality_note = result.get("quality_note", "")

    # Tone post-processing (English target only)
    if tone in ("casual", "slang"):
        variants = get_tone_variants(text, translated, target)
        if tone == "casual":
            translated = variants.get("casual", translated)
        elif tone == "slang":
            slang = variants.get("slang", "")
            if slang and "Install Ollama" not in slang:
                translated = slang
            else:
                quality_note = "Slang variants require Ollama. Showing base translation."

    # Pronunciation guide
    pronunciation = get_pronunciation(translated, target)

    return {
        "translated":    translated,
        "backend":       result.get("backend_used", "online"),
        "quality_note":  quality_note,
        "pronunciation": pronunciation,
    }


@app.post("/api/translate")
async def api_translate(req: TranslateRequest):
    if not req.text.strip():
        return {"error": "Please enter some text to translate."}
    if len(req.text) > 50000:
        return {"error": "Text is too long. Maximum 50,000 characters."}

    data = _do_translate(req.text, req.source, req.target, req.tone)

    if "error" not in data:
        # Auto-save to history
        try:
            source_lang = req.source
            if source_lang == "auto":
                source_lang = detect_language(req.text).get("language_code", "auto")
            save_translation(
                source_text=req.text[:500],
                translated_text=data["translated"][:500],
                source_lang=source_lang,
                target_lang=req.target,
            )
        except Exception:
            pass

    return data


# ── Parallel translation (Compare Mode) ──────────────────────────────────
@app.post("/api/translate/parallel")
async def api_parallel_translate(data: dict):
    text    = data.get("text", "")
    source  = data.get("source", "auto")
    targets = data.get("targets", ["hi", "fr", "es"])

    if not text.strip():
        return {"error": "Please enter text to translate."}

    results = {}
    for lang_code in targets[:3]:
        try:
            r = cached_translate(text, source, lang_code)
            lang_info = get_language_by_code(lang_code)
            results[lang_code] = {
                "text":      r.get("translated_text", ""),
                "lang_name": lang_info.get("name", lang_code),
                "flag":      lang_info.get("flag", "🌐"),
                "error":     r["backend_used"] == "error",
            }
        except Exception as exc:
            results[lang_code] = {"text": "", "lang_name": lang_code, "error": True}

    return {"results": results}


# ── TTS ───────────────────────────────────────────────────────────────────
class SpeakRequest(BaseModel):
    text: str
    lang: str = "en"


@app.post("/api/speak")
async def api_speak(req: SpeakRequest):
    if not req.text.strip():
        raise HTTPException(status_code=400, detail="No text provided.")
    result = generate_speech(req.text[:500], req.lang)
    if not result["audio_bytes"]:
        raise HTTPException(
            status_code=500,
            detail=result.get("error") or "Audio generation failed.",
        )
    return StreamingResponse(
        io.BytesIO(result["audio_bytes"]),
        media_type="audio/mpeg",
        headers={"Content-Disposition": "inline; filename=speech.mp3"},
    )


# ── Word explanation ──────────────────────────────────────────────────────
class ExplainRequest(BaseModel):
    word: str
    lang: str = "en"


@app.post("/api/explain")
async def api_explain(req: ExplainRequest):
    if not req.word.strip() or not is_explainable(req.word):
        return {"available": False}
    return get_word_explanation(req.word)


# ── Cultural note ─────────────────────────────────────────────────────────
@app.post("/api/cultural-note")
async def api_cultural_note(data: dict):
    note = get_cultural_note(data.get("target_lang", ""), data.get("text", ""))
    return {"note": note}


# ── Summarize & Translate ─────────────────────────────────────────────────
@app.post("/api/summarize-translate")
async def api_summarize_translate(data: dict):
    text        = data.get("text", "").strip()
    target_lang = data.get("target_lang", "hi")

    if not text:
        return {"error": True, "message": "Please paste some text first."}

    word_count = len(text.split())
    if word_count < 40:
        return {
            "error":   True,
            "message": f"Text is too short ({word_count} words). Please paste at least 40 words — a paragraph or article works best.",
        }

    # Determine number of summary sentences based on input length
    if word_count < 100:
        max_sentences = 2
    elif word_count < 300:
        max_sentences = 3
    elif word_count < 600:
        max_sentences = 4
    else:
        max_sentences = 5

    try:
        summary = summarize_text(text, max_sentences=max_sentences)
    except Exception as exc:
        return {"error": True, "message": f"Summarization failed: {str(exc)}"}

    # Translate the summary
    try:
        tr_result = cached_translate(summary, "auto", target_lang)
        translated_summary = tr_result.get("translated_text", "")
    except Exception:
        translated_summary = ""

    summary_word_count = len(summary.split())
    reduction = round((1 - summary_word_count / word_count) * 100)

    return {
        "error":              False,
        "original_word_count": word_count,
        "summary":             summary,
        "summary_word_count":  summary_word_count,
        "translated_summary":  translated_summary,
        "target_lang":         target_lang,
        "reduction_percent":   max(reduction, 10),
    }


# ── Document Translation ──────────────────────────────────────────────────
@app.post("/api/document")
async def api_document(
    file: UploadFile = File(...),
    target_lang: str = Form("en"),
):
    try:
        content = await file.read()

        if len(content) > 10 * 1024 * 1024:
            return {"error": "File is too large. Maximum size is 10 MB."}

        filename = (file.filename or "").lower()

        def do_translate(text, src, tgt):
            return translate(text, src, tgt)

        if filename.endswith(".pdf"):
            result = translate_pdf(content, target_lang, do_translate)
            translated_text = result.get("translated_text", "")

        elif filename.endswith(".docx"):
            result = translate_docx(content, target_lang, do_translate)
            translated_text = (
                f"[DOCX translated — {result.get('paragraph_count', 0)} paragraphs]\n\n"
                "Click 'Download DOCX' to get the formatted file."
            )
            if result.get("success") and result.get("docx_bytes"):
                import base64
                return {
                    "translated":    translated_text,
                    "filename":      file.filename,
                    "docx_b64":      base64.b64encode(result["docx_bytes"]).decode(),
                    "docx_filename": f"translated_{file.filename}",
                }

        elif filename.endswith(".txt"):
            result = translate_txt(content, target_lang, do_translate)
            translated_text = result.get("translated_text", "")

        else:
            return {"error": "Unsupported file type. Please upload a PDF, DOCX, or TXT file."}

        if not result.get("success"):
            err = result.get("error") or "Document translation failed."
            # Return friendly message for PDF failures
            if filename.endswith(".pdf"):
                return {
                    "error": (
                        f"{err} If it is a scanned document, "
                        "please convert it to DOCX first."
                    )
                }
            return {"error": err}

        return {"translated": translated_text, "filename": file.filename}

    except Exception as exc:
        return {"error": f"Unexpected error: {exc}"}


# ── History ───────────────────────────────────────────────────────────────
@app.get("/api/history")
async def api_get_history():
    return get_history(limit=200)


@app.delete("/api/history")
async def api_clear_history():
    return {"success": clear_history()}


@app.get("/api/history/export")
async def api_export_history():
    csv_data = export_csv()
    if not csv_data:
        raise HTTPException(status_code=404, detail="No history to export.")
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=history.csv"},
    )


# ── Phrasebook ────────────────────────────────────────────────────────────
class SavePhraseRequest(BaseModel):
    original_text:   str
    translated_text: str
    source_lang:     str
    target_lang:     str
    pronunciation:   str = ""


@app.get("/api/phrasebook")
async def api_get_phrasebook(lang: Optional[str] = None):
    return get_phrasebook(filter_lang=lang)


@app.post("/api/phrasebook/save")
async def api_save_phrase(req: SavePhraseRequest):
    success = save_to_phrasebook(
        req.original_text, req.translated_text,
        req.source_lang, req.target_lang, req.pronunciation,
    )
    return {"success": success}


@app.delete("/api/phrasebook/{phrase_id}")
async def api_delete_phrase(phrase_id: int):
    return {"success": delete_from_phrasebook(phrase_id)}


@app.get("/api/phrasebook/export")
async def api_export_phrasebook():
    csv_data = export_phrasebook_csv()
    if not csv_data:
        raise HTTPException(status_code=404, detail="Phrasebook is empty.")
    return StreamingResponse(
        io.StringIO(csv_data),
        media_type="text/csv",
        headers={"Content-Disposition": "attachment; filename=phrasebook.csv"},
    )
