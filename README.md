# PolyglotAI — Multilingual Translator

![Python](https://img.shields.io/badge/Python-3.10%2B-blue?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.110%2B-009688?logo=fastapi&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?logo=opensourceinitiative)
![No API Key](https://img.shields.io/badge/API%20Key-Not%20Required-brightgreen)
![Platform](https://img.shields.io/badge/Platform-macOS%20%7C%20Linux%20%7C%20Windows-lightgrey)

> **Translate. Understand. Learn. — Free & Open Source.**

PolyglotAI is a full-stack translation web app powered by **FastAPI** and a clean **HTML/CSS/JS** frontend. It supports 60+ languages, tone-aware translations, document translation, a personal phrasebook, and much more — all running locally with **no paid API keys required**.

---

## Screenshots

![App Screenshot](assets/screenshot.png)

> *PolyglotAI running at `http://localhost:8000`*

---

## Features

### Core Translation
- Translate between **60+ languages** with auto-detection
- **Automatic language detection** with confidence score (Hinglish & Devanagari aware)
- **Tone selection** — Formal, Casual, or Slang translations
- **Pronunciation guide** for translated text
- **Tone/emotion detection** of input text (happy, sad, angry, formal, questioning)

### Speech & Vocabulary
- **Text-to-Speech** — listen to source and translated text (gTTS)
- **Word meanings** — definitions, synonyms, antonyms via NLTK WordNet
- **Cultural notes** — contextual tips for the target language

### Documents & Summarization
- **Document translation** — upload and translate PDF, DOCX, and TXT files (up to 10 MB)
- **Summarize & Translate** — extractive summarization with automatic translated summary
- **Download** translated documents as `.txt` or `.docx`

### Compare & Save
- **Compare 3 Languages** — see translations side-by-side
- **Phrasebook** — star and save favourite translations
- **Translation history** — auto-saved locally with CSV export
- **Phrasebook export** — download saved phrases as CSV

### Design
- **Modern, clean UI** — responsive single-page app
- **Searchable language dropdowns** with flags and native names
- **Mobile responsive** — works on all screen sizes
- **No API key needed** — uses Google's free translation endpoint via `deep-translator`

---

## Quick Start

### Prerequisites

- Python 3.10 or higher
- `pip` package manager
- (Optional) [Tesseract OCR](#ocr-setup-optional) for image text extraction

### Installation

```bash
# 1. Clone the repository
git clone https://github.com/yourusername/polyglot_ai.git
cd polyglot_ai

# 2. Create & activate a virtual environment
python -m venv venv
source venv/bin/activate        # macOS / Linux
# venv\Scripts\activate         # Windows

# 3. Install dependencies
pip install -r requirements.txt

# 4. Start the server
uvicorn main:app --reload
```

Open **http://localhost:8000** in your browser.

---

## Project Structure

```
polyglot_ai/
├── main.py                     # FastAPI application & all API routes
├── requirements.txt            # Python dependencies
├── static/
│   └── index.html              # Single-page frontend (HTML + CSS + JS)
├── core/
│   ├── __init__.py
│   ├── translator.py           # Translation engine (deep-translator + caching)
│   ├── detector.py             # Language detection + tone analysis
│   ├── explainer.py            # Word meanings, pronunciation, cultural notes
│   ├── speech.py               # Text-to-Speech (gTTS)
│   ├── ocr.py                  # Image OCR (pytesseract)
│   ├── document.py             # PDF / DOCX / TXT translation
│   └── database.py             # SQLite history & phrasebook
├── utils/
│   ├── __init__.py
│   ├── languages.py            # 60+ language definitions with flags
│   └── helpers.py              # Chunking, retry, tone helpers
└── assets/
    └── screenshot.png          # App screenshot
```

---

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| `GET` | `/` | Serve the frontend |
| `GET` | `/api/languages` | List all supported languages |
| `POST` | `/api/detect` | Detect language of input text |
| `POST` | `/api/tone` | Detect tone/emotion of text |
| `POST` | `/api/translate` | Translate text |
| `POST` | `/api/translate/parallel` | Translate to 3 languages at once |
| `POST` | `/api/speak` | Generate TTS audio |
| `POST` | `/api/explain` | Get word definition & synonyms |
| `POST` | `/api/cultural-note` | Get cultural context for translation |
| `POST` | `/api/summarize-translate` | Summarize & translate long text |
| `POST` | `/api/document` | Translate uploaded document |
| `GET` | `/api/history` | Get translation history |
| `DELETE` | `/api/history` | Clear all history |
| `GET` | `/api/history/export` | Export history as CSV |
| `GET` | `/api/phrasebook` | Get saved phrases |
| `POST` | `/api/phrasebook/save` | Save a phrase |
| `DELETE` | `/api/phrasebook/{id}` | Delete a saved phrase |
| `GET` | `/api/phrasebook/export` | Export phrasebook as CSV |

---

## Tech Stack

| Layer | Technology | Purpose |
|-------|-----------|---------|
| **Backend** | FastAPI | REST API server |
| **Server** | Uvicorn | ASGI web server |
| **Frontend** | HTML / CSS / JS | Single-page application |
| **Translation** | deep-translator | Google free translation endpoint |
| **Language Detection** | langdetect | Auto-detect input language |
| **Word Meanings** | NLTK WordNet | Definitions, synonyms & antonyms |
| **Text-to-Speech** | gTTS | Audio generation |
| **PDF Processing** | PyMuPDF | Extract text from PDFs |
| **DOCX Processing** | python-docx | Read/write Word documents |
| **Database** | SQLite | Local translation history & phrasebook |

---

## Requirements

All dependencies are in `requirements.txt`:

| Package | Purpose |
|---------|---------|
| `fastapi` | Web framework |
| `uvicorn` | ASGI server |
| `python-multipart` | File upload handling |
| `deep-translator` | Google free translation endpoint |
| `langdetect` | Language identification |
| `nltk` | WordNet definitions & synonyms |
| `gTTS` | Text-to-Speech |
| `pymupdf` | PDF text extraction |
| `python-docx` | Word document handling |
| `pandas` | CSV export |
| `requests` | HTTP client |

---

## Supported Languages (60+)

English, Hindi, Marathi, Gujarati, Bengali, Tamil, Telugu, Punjabi, Kannada, Malayalam, Urdu, French, Spanish, German, Italian, Portuguese, Dutch, Russian, Japanese, Chinese (Simplified/Traditional), Korean, Arabic, Turkish, Polish, Swedish, Norwegian, Danish, Finnish, Greek, Hebrew, Thai, Vietnamese, Indonesian, Malay, Filipino, Swahili, Persian, Ukrainian, Czech, Romanian, Hungarian, Bulgarian, Croatian, Slovak, Slovenian, Lithuanian, Latvian, Estonian, Nepali, Sinhala, Burmese, Khmer, Mongolian, Azerbaijani, Georgian, Armenian, Amharic, and more.

---

## OCR Setup (Optional)

Image text extraction requires **Tesseract OCR** installed on your system:

| Platform | Command |
|----------|---------|
| macOS | `brew install tesseract` |
| Ubuntu/Debian | `sudo apt-get install tesseract-ocr` |
| Windows | [Download from UB-Mannheim](https://github.com/UB-Mannheim/tesseract/wiki) |

---

## Contributing

1. Fork the repository
2. Create your feature branch: `git checkout -b feature/your-feature`
3. Commit your changes: `git commit -m 'Add your feature'`
4. Push to the branch: `git push origin feature/your-feature`
5. Open a Pull Request

---

## License

This project is licensed under the **MIT License** — see the [LICENSE](LICENSE) file for details.

---

*Built with Python, FastAPI, and open-source tools.*
