#!/usr/bin/env python3
"""
CodeAlpha Task 1 - Language Translation Tool

Stdlib-only Python server. No pip installs required.

- Serves a single-page UI (index.html)
- GET  /api/languages
- GET  /api/translate?q=Hello&source=en&target=hi
- POST /api/translate  {"text": "Hello", "source": "en", "target": "hi"}

Translation uses the free MyMemory API (no key):
    https://api.mymemory.translated.net/get?q=...&langpair=en|hi

If the API is unreachable / fails, a small offline phrasebook of common
phrases is used as a fallback. Every response labels its source clearly
("MyMemory API" or "Offline phrasebook") so a fallback result is never
passed off as a live API translation.
"""

import json
import os
import re
import urllib.error
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
MYMEMORY_URL = "https://api.mymemory.translated.net/get"
MAX_TEXT_LEN = 500  # MyMemory free endpoint limit per query

LANGUAGES = {
    "en": "English",
    "hi": "Hindi",
    "es": "Spanish",
    "fr": "French",
    "de": "German",
    "ja": "Japanese",
    "ur": "Urdu",
    "bn": "Bengali",
    "ta": "Tamil",
    "te": "Telugu",
}

# ---------------------------------------------------------------------------
# Offline phrasebook: English phrase -> {language code: translation}
# Covers every supported language, so any source/target pair works offline
# for these common phrases (via the English pivot).
# ---------------------------------------------------------------------------
PHRASEBOOK = {
    "hello": {"en": "Hello", "hi": "नमस्ते", "es": "Hola", "fr": "Bonjour",
              "de": "Hallo", "ja": "こんにちは", "ur": "السلام علیکم",
              "bn": "হ্যালো", "ta": "வணக்கம்", "te": "హలో"},
    "thank you": {"en": "Thank you", "hi": "धन्यवाद", "es": "Gracias",
                  "fr": "Merci", "de": "Danke", "ja": "ありがとう",
                  "ur": "شکریہ", "bn": "ধন্যবাদ", "ta": "நன்றி",
                  "te": "ధన్యవాదాలు"},
    "good morning": {"en": "Good morning", "hi": "सुप्रभात",
                     "es": "Buenos días", "fr": "Bonjour",
                     "de": "Guten Morgen", "ja": "おはようございます",
                     "ur": "صبح بخیر", "bn": "সুপ্রভাত", "ta": "காலை வணக்கம்",
                     "te": "శుభోదయం"},
    "good night": {"en": "Good night", "hi": "शुभ रात्रि",
                   "es": "Buenas noches", "fr": "Bonne nuit",
                   "de": "Gute Nacht", "ja": "おやすみなさい",
                   "ur": "شب بخیر", "bn": "শুভ রাত্রি", "ta": "இனிய இரவு",
                   "te": "శుభరాత్రి"},
    "how are you": {"en": "How are you?", "hi": "आप कैसे हैं?",
                    "es": "¿Cómo estás?", "fr": "Comment allez-vous ?",
                    "de": "Wie geht es dir?", "ja": "お元気ですか？",
                    "ur": "آپ کیسے ہیں؟", "bn": "আপনি কেমন আছেন?",
                    "ta": "நீங்கள் எப்படி இருக்கிறீர்கள்?",
                    "te": "మీరు ఎలా ఉన్నారు?"},
    "goodbye": {"en": "Goodbye", "hi": "अलविदा", "es": "Adiós",
                "fr": "Au revoir", "de": "Auf Wiedersehen",
                "ja": "さようなら", "ur": "خدا حافظ", "bn": "বিদায়",
                "ta": "பிரியாவிடை", "te": "వీడ్కోలు"},
    "please": {"en": "Please", "hi": "कृपया", "es": "Por favor",
               "fr": "S'il vous plaît", "de": "Bitte", "ja": "お願いします",
               "ur": "براہ کرم", "bn": "অনুগ্রহ করে", "ta": "தயவுசெய்து",
               "te": "దయచేసి"},
    "yes": {"en": "Yes", "hi": "हाँ", "es": "Sí", "fr": "Oui", "de": "Ja",
            "ja": "はい", "ur": "ہاں", "bn": "হ্যাঁ", "ta": "ஆம்", "te": "అవును"},
    "no": {"en": "No", "hi": "नहीं", "es": "No", "fr": "Non", "de": "Nein",
           "ja": "いいえ", "ur": "نہیں", "bn": "না", "ta": "இல்லை",
           "te": "కాదు"},
    "welcome": {"en": "Welcome", "hi": "स्वागत है", "es": "Bienvenido",
                "fr": "Bienvenue", "de": "Willkommen", "ja": "ようこそ",
                "ur": "خوش آمدید", "bn": "স্বাগতম", "ta": "வரவேற்கிறோம்",
                "te": "స్వాగతం"},
    "what is your name": {"en": "What is your name?",
                          "hi": "आपका नाम क्या है?",
                          "es": "¿Cómo te llamas?",
                          "fr": "Comment vous appelez-vous ?",
                          "de": "Wie heißt du?",
                          "ja": "お名前は何ですか？",
                          "ur": "آپ کا نام کیا ہے؟",
                          "bn": "আপনার নাম কী?",
                          "ta": "உங்கள் பெயர் என்ன?",
                          "te": "మీ పేరు ఏమిటి?"},
    "i love india": {"en": "I love India", "hi": "मुझे भारत से प्यार है",
                     "es": "Amo la India", "fr": "J'aime l'Inde",
                     "de": "Ich liebe Indien", "ja": "インドが大好きです",
                     "ur": "مجھے بھارت سے محبت ہے", "bn": "আমি ভারতকে ভালোবাসি",
                     "ta": "நான் இந்தியாவை நேசிக்கிறேன்",
                     "te": "నేను భారతదేశాన్ని ప్రేమిస్తున్నాను"},
}


def normalize(text):
    """Lowercase, strip punctuation/extra spaces for phrasebook lookup."""
    text = (text or "").strip().lower()
    text = re.sub(r"[.!?।؟،,;:]+$", "", text).strip()
    text = re.sub(r"\s+", " ", text)
    return text


def validate_language(code):
    """Return the normalised code, or raise ValueError if unsupported."""
    code = (code or "").strip().lower()
    if code not in LANGUAGES:
        raise ValueError(
            "Unsupported language '%s'. Supported: %s"
            % (code, ", ".join(sorted(LANGUAGES)))
        )
    return code


def validate_request(text, source, target):
    text = (text or "").strip()
    if not text:
        raise ValueError("Text is empty. Please enter something to translate.")
    if len(text) > MAX_TEXT_LEN:
        raise ValueError(
            "Text is too long (%d chars). Maximum is %d characters."
            % (len(text), MAX_TEXT_LEN)
        )
    source = validate_language(source)
    target = validate_language(target)
    if source == target:
        raise ValueError("Source and target languages are the same.")
    return text, source, target


def phrasebook_translate(text, source, target):
    """
    Offline translation for common phrases. Returns None if the phrase
    is not in the phrasebook. Works for any language pair via English pivot.
    """
    wanted = normalize(text)
    for english_key, translations in PHRASEBOOK.items():
        source_text = translations.get(source, "")
        if normalize(source_text) == wanted or (
            source == "en" and english_key == wanted
        ):
            return translations.get(target)
    return None


def mymemory_translate(text, source, target, timeout=8):
    """Call the free MyMemory API. Raises on any failure.

    Optional: set MYMEMORY_EMAIL to your email to raise the free daily
    quota (MyMemory's documented `de` parameter).
    """
    params = {"q": text, "langpair": "%s|%s" % (source, target)}
    email = os.environ.get("MYMEMORY_EMAIL", "").strip()
    if email:
        params["de"] = email
    query = urllib.parse.urlencode(params)
    request = urllib.request.Request(
        "%s?%s" % (MYMEMORY_URL, query),
        headers={"User-Agent": "CodeAlpha-LanguageTranslationTool/1.0"},
    )
    with urllib.request.urlopen(request, timeout=timeout) as response:
        payload = json.loads(response.read().decode("utf-8"))
    status = str(payload.get("responseStatus", ""))
    translated = (
        (payload.get("responseData") or {}).get("translatedText") or ""
    ).strip()
    # MyMemory returns quota / error text inside translatedText sometimes.
    if status != "200" or not translated:
        raise RuntimeError("MyMemory API status %s" % (status or "unknown"))
    lowered = translated.lower()
    if "quota" in lowered or "invalid" in lowered and "langpair" in lowered:
        raise RuntimeError("MyMemory API: %s" % translated[:120])
    return translated


def translate(text, source, target, force_offline=False, api_fn=None):
    """
    Main entry point. Returns a dict:
      {original, translated, source, target, source_label}
    Raises ValueError for bad input, RuntimeError if no translation route works.
    api_fn is injectable for tests (no network in tests).
    """
    text, source, target = validate_request(text, source, target)

    if not force_offline:
        try:
            fn = api_fn or mymemory_translate
            translated = fn(text, source, target)
            return {
                "original": text,
                "translated": translated,
                "source": source,
                "target": target,
                "source_label": "MyMemory API",
            }
        except Exception:
            pass  # fall through to the offline phrasebook

    translated = phrasebook_translate(text, source, target)
    if translated:
        return {
            "original": text,
            "translated": translated,
            "source": source,
            "target": target,
            "source_label": "Offline phrasebook (API unavailable)",
        }
    raise RuntimeError(
        "Translation unavailable: the API could not be reached and this "
        "phrase is not in the offline phrasebook. Check your internet "
        "connection, or try a common phrase like 'Hello' or 'Thank you'."
    )


class Handler(BaseHTTPRequestHandler):
    def log_message(self, fmt, *args):  # keep console quiet-ish
        pass

    def _send_json(self, status, obj):
        body = json.dumps(obj, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _send_file(self, filename, content_type):
        path = os.path.join(BASE_DIR, filename)
        try:
            with open(path, "rb") as fh:
                body = fh.read()
        except OSError:
            self._send_json(404, {"error": "Not found"})
            return
        self.send_response(200)
        self.send_header("Content-Type", content_type)
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def do_GET(self):
        parsed = urllib.parse.urlparse(self.path)
        params = urllib.parse.parse_qs(parsed.query)
        if parsed.path in ("/", "/index.html"):
            self._send_file("index.html", "text/html; charset=utf-8")
        elif parsed.path == "/api/languages":
            self._send_json(200, {"languages": LANGUAGES})
        elif parsed.path == "/api/translate":
            self._handle_translate(
                text=(params.get("q") or params.get("text") or [""])[0],
                source=(params.get("source") or ["en"])[0],
                target=(params.get("target") or ["hi"])[0],
                force_offline=(params.get("offline") or ["0"])[0] in ("1", "true"),
            )
        elif parsed.path == "/api/health":
            self._send_json(200, {"status": "ok"})
        else:
            self._send_json(404, {"error": "Not found"})

    def do_POST(self):
        parsed = urllib.parse.urlparse(self.path)
        if parsed.path != "/api/translate":
            self._send_json(404, {"error": "Not found"})
            return
        try:
            length = int(self.headers.get("Content-Length") or 0)
            raw = self.rfile.read(length) if length else b"{}"
            data = json.loads(raw.decode("utf-8") or "{}")
        except (ValueError, UnicodeDecodeError):
            self._send_json(400, {"error": "Invalid JSON body."})
            return
        self._handle_translate(
            text=data.get("text", data.get("q", "")),
            source=data.get("source", "en"),
            target=data.get("target", "hi"),
            force_offline=bool(data.get("offline", False)),
        )

    def _handle_translate(self, text, source, target, force_offline=False):
        try:
            result = translate(text, source, target, force_offline=force_offline)
        except ValueError as exc:
            self._send_json(400, {"error": str(exc)})
            return
        except RuntimeError as exc:
            self._send_json(502, {"error": str(exc)})
            return
        self._send_json(200, result)


def main():
    port = int(os.environ.get("PORT", "8000"))
    server = ThreadingHTTPServer(("0.0.0.0", port), Handler)
    print("Language Translation Tool running at http://localhost:%d" % port)
    print("Press Ctrl+C to stop.")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nStopped.")


if __name__ == "__main__":
    main()
