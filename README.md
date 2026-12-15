# Language Translation Tool

**CodeAlpha Artificial Intelligence Internship — Task 1**

A web-based language translation tool. Enter text, select the source and
target languages, and get the translated text instantly — with copy-to-clipboard
and text-to-speech playback.

## Features

- 🌐 **10 languages:** English, Hindi, Spanish, French, German, Japanese,
  Urdu, Bengali, Tamil, Telugu
- 🔤 Enter text (up to 500 characters, with a live character counter)
- ⇄ **Swap languages** button (also moves the translation into the input box)
- 📋 **Copy** translated text to the clipboard
- 🔊 **Text-to-speech** playback of the translation (browser `speechSynthesis`,
  correct voice/language tag per target language)
- ⚡ Example phrase chips for a quick demo (Hello, Thank you, …)
- 📴 **Offline fallback:** if the translation API is unreachable, common
  phrases are translated from a built-in phrasebook. The UI always labels
  the source — `MyMemory API` or `Offline phrasebook (API unavailable)` —
  so a fallback result is never passed off as a live translation.
- ✅ Input validation with clear error messages (empty text, same source/target,
  unsupported language, text too long)

## How it works

```
Browser (index.html)
   │  POST /api/translate  {"text": "Hello", "source": "en", "target": "hi"}
   ▼
app.py  (Python standard library only — http.server)
   │  GET https://api.mymemory.translated.net/get?q=Hello&langpair=en|hi
   ▼
MyMemory free Translation API (no API key required)
   │  on failure ▼
Offline phrasebook (common phrases, all 10 languages)
```

The backend is **Python standard library only** — no `pip install` needed.
The frontend is a single HTML page with vanilla JavaScript (no frameworks).

### API endpoints

| Endpoint | Description |
|---|---|
| `GET /` | The web UI |
| `GET /api/languages` | Supported languages as JSON |
| `GET /api/translate?q=Hello&source=en&target=hi` | Translate (GET) |
| `POST /api/translate` `{"text","source","target"}` | Translate (POST) |
| `GET /api/health` | `{"status": "ok"}` |

Add `offline=1` (GET) or `"offline": true` (POST) to force the phrasebook —
useful for demos without internet.

Example response:

```json
{
  "original": "Hello",
  "translated": "नमस्ते",
  "source": "en",
  "target": "hi",
  "source_label": "MyMemory API"
}
```

## Run it

Requires Python 3.8+ (standard library only).

```bash
cd CodeAlpha_LanguageTranslationTool
python3 app.py
```

Then open <http://localhost:8000> in your browser.

To use a different port:

```bash
PORT=5000 python3 app.py
```

Optional — raise the free MyMemory daily quota by passing your email
(MyMemory's documented `de` parameter):

```bash
MYMEMORY_EMAIL=you@example.com python3 app.py
```

## Run the tests

Offline unit tests (no network — the API is mocked):

```bash
python3 -m unittest discover -s tests -v
```

Tests cover language validation, phrasebook fallback in every language pair,
API success/failure handling, and source labelling.

## Screenshots

> Add screenshots here before submitting (for the GitHub repo / LinkedIn post):
>
> 1. **Main screen** — the translation card with source/target dropdowns,
>    swap button, input box and character counter.
> 2. **English → Hindi** — translate “Hello” and show “नमस्ते” with the
>    “Source: MyMemory API” label.
> 3. **Copy & Listen** — the Copy and Text-to-Speech buttons under the result.
> 4. **Another language pair** — e.g. English → Japanese or Hindi → Spanish
>    using the swap button.

## Tech stack

- **Backend:** Python 3 (standard library — `http.server`, `urllib`, `json`)
- **Translation API:** [MyMemory](https://mymemory.translated.net/) free API (no key)
- **Frontend:** HTML, CSS, vanilla JavaScript (`fetch`, Clipboard API,
  Web Speech API `speechSynthesis`)
- **Tests:** Python `unittest`

## Project structure

```
CodeAlpha_LanguageTranslationTool/
├── app.py                        # Server + translation logic + phrasebook
├── index.html                    # Single-page UI
├── README.md
└── tests/
    └── test_translation.py       # Offline unit tests
```

## Notes / limitations

- MyMemory's free endpoint accepts up to 500 characters per query and has a
  daily anonymous quota; the offline phrasebook covers common phrases if the
  quota or network fails.
- Text-to-speech quality depends on the voices installed in the user's browser.

---

**Author:** Pankaj Bagariya (a.k.a. **Starlight**) · [github.com/starlightmii](https://github.com/starlightmii)
