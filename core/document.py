"""
Document translation — PDF (PyMuPDF lazy import + pure-Python fallback)
and DOCX (python-docx).
"""

import io
import re

# ── python-docx ───────────────────────────────────────────────────────────
_docx_available = False
try:
    from docx import Document as DocxDocument
    _docx_available = True
except ImportError:
    pass


# ── PDF helpers ───────────────────────────────────────────────────────────

def _extract_pdf_fallback(file_bytes: bytes) -> str:
    """
    Pure-Python PDF text extraction — no external dependencies.
    Reads raw BT...ET text blocks from the PDF binary stream.
    """
    try:
        content = file_bytes.decode("latin-1", errors="ignore")
        text_blocks = re.findall(r"BT(.*?)ET", content, re.DOTALL)
        parts = []
        for block in text_blocks:
            strings = re.findall(r"\((.*?)\)", block)
            for s in strings:
                cleaned = s.replace("\\n", "\n").replace("\\r", "").strip()
                if cleaned and len(cleaned) > 1:
                    parts.append(cleaned)
        result = " ".join(parts).strip()
        return result if result else (
            "Could not extract text from this PDF. "
            "It may be a scanned image — please convert to DOCX and try again."
        )
    except Exception:
        return "PDF text extraction failed. Please try a DOCX file instead."


def _extract_pdf_text(file_bytes: bytes) -> dict:
    """
    Try PyMuPDF first, fall back to pure-Python extractor.
    Returns {"text": str, "method": str, "error": bool, "message": str}
    """
    # Lazy import — handles both package names
    fitz = None
    try:
        import fitz as _fitz
        fitz = _fitz
    except ImportError:
        try:
            import pymupdf as _fitz   # newer pymupdf wheel name
            fitz = _fitz
        except ImportError:
            pass

    if fitz is None:
        # No PyMuPDF — use pure-Python fallback
        text = _extract_pdf_fallback(file_bytes)
        return {"text": text, "method": "fallback", "error": False, "message": ""}

    try:
        doc = fitz.open(stream=file_bytes, filetype="pdf")
        pages_text = []
        for page in doc:
            pages_text.append(page.get_text("text"))
        doc.close()
        full_text = "\n\n".join(pages_text)

        if not full_text.strip():
            return {
                "text": "",
                "method": "pymupdf",
                "error": True,
                "message": (
                    "Could not extract text from this PDF. "
                    "It may be a scanned image PDF — "
                    "please convert it to DOCX first."
                ),
            }
        return {"text": full_text, "method": "pymupdf", "error": False, "message": ""}

    except Exception as exc:
        # PyMuPDF failed — try fallback
        text = _extract_pdf_fallback(file_bytes)
        return {"text": text, "method": "fallback", "error": False, "message": str(exc)}


# ── Public API ────────────────────────────────────────────────────────────

def translate_pdf(pdf_bytes: bytes, target_lang: str, translator_fn) -> dict:
    """
    Extract PDF text and translate it.
    translator_fn(text, src, tgt) -> dict with 'translated_text' key.
    """
    result = {"translated_text": "", "page_count": 0, "success": False, "error": None}

    try:
        extraction = _extract_pdf_text(pdf_bytes)

        if extraction["error"]:
            result["error"] = extraction["message"]
            return result

        full_text = extraction["text"]
        if not full_text.strip():
            result["error"] = (
                "Could not extract any text from this PDF. "
                "If it is a scanned document, please convert it to DOCX first."
            )
            return result

        # Split into page-sized chunks for translation
        pages = [p for p in full_text.split("\n\n") if p.strip()]
        result["page_count"] = len(pages)

        translated_parts = []
        for i, chunk in enumerate(pages):
            try:
                tr = translator_fn(chunk, "auto", target_lang)
                translated_parts.append(tr.get("translated_text", chunk))
            except Exception as exc:
                translated_parts.append(f"[Translation error on chunk {i+1}: {exc}]")

        result["translated_text"] = "\n\n".join(translated_parts)
        result["success"] = True

    except Exception as exc:
        result["error"] = f"PDF translation failed: {exc}"

    return result


def translate_docx(docx_bytes: bytes, target_lang: str, translator_fn) -> dict:
    """
    Translate a DOCX file paragraph by paragraph, preserving headings.
    Returns new DOCX bytes in result["docx_bytes"].
    """
    result = {"docx_bytes": None, "paragraph_count": 0, "success": False, "error": None}

    if not _docx_available:
        result["error"] = "python-docx is not installed. Run: pip install python-docx"
        return result

    try:
        doc = DocxDocument(io.BytesIO(docx_bytes))
        new_doc = DocxDocument()
        para_count = 0

        for para in doc.paragraphs:
            if not para.text.strip():
                new_doc.add_paragraph("")
                continue
            try:
                tr = translator_fn(para.text, "auto", target_lang)
                translated = tr.get("translated_text", para.text)
            except Exception:
                translated = para.text

            if para.style.name.startswith("Heading"):
                level = int(para.style.name[-1]) if para.style.name[-1].isdigit() else 1
                new_doc.add_heading(translated, level=level)
            else:
                new_doc.add_paragraph(translated)
            para_count += 1

        buf = io.BytesIO()
        new_doc.save(buf)
        buf.seek(0)
        result["docx_bytes"] = buf.read()
        result["paragraph_count"] = para_count
        result["success"] = True

    except Exception as exc:
        result["error"] = f"DOCX translation failed: {exc}"

    return result


def translate_txt(txt_bytes: bytes, target_lang: str, translator_fn) -> dict:
    """Translate a plain-text file."""
    result = {"translated_text": "", "success": False, "error": None}
    try:
        text = txt_bytes.decode("utf-8", errors="replace")
        tr = translator_fn(text, "auto", target_lang)
        result["translated_text"] = tr.get("translated_text", text)
        result["success"] = True
    except Exception as exc:
        result["error"] = f"TXT translation failed: {exc}"
    return result
