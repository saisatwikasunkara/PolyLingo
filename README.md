# PolyLingo — Multilingual AI chatbot

A Flask-based multilingual AI chat demo for English, Hindi, Telugu, Gujarati, and code-mixed messages. The UI includes browser speech recognition and browser text-to-speech where supported.

## 1. Requirements
- Python 3.10 or newer
- A GroqCloud API key
- Chrome or another supported browser for voice input

## 2. Setup on Windows / VS Code

Open the project folder in VS Code. In the terminal, run:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
```

If PowerShell blocks activation, you can run `python -m pip install -r requirements.txt` without activating the virtual environment.

## 3. Configure the API key

Copy `.env.example` to a new file named `.env` in the project root. Put your own key in `GROQ_API_KEY`.

Example:

```dotenv
GROQ_API_KEY=your_real_key_here
GROQ_MODEL=openai/gpt-oss-20b
PORT=5000
```

Never share `.env` or commit it to Git. If a key was exposed, revoke it in GroqCloud and create a new one.

Model availability and free-tier limits can change. If Groq reports that the model is unavailable, choose a currently enabled chat model from https://console.groq.com/docs/models and update `GROQ_MODEL`.

## 4. Run the app

```powershell
python app.py
```

Open http://127.0.0.1:5000

## Notes
- The HTML template is `templates/index.html`.
- CSS and JavaScript are under `static/`.
- The `/api/health` endpoint reports whether the key is configured (it does not expose the key).
- Voice input uses the browser's SpeechRecognition API, which is not supported by every browser.
- Read-aloud uses browser SpeechSynthesis and depends on installed voices.
- Language detection and intent cards in this demo are lightweight UI heuristics, not trained classifiers.
- Web search is not implemented in this Groq edition.


## Dataset files for submission
See the `datasets/` directory for CSV datasets and a detailed data dictionary. These are synthetic/curated educational examples; their origins and limitations are documented in `datasets/README.md`. To print row counts, run `python datasets/inspect_datasets.py`.


## Multilingual voice features
- Voice input records audio in the browser and sends it to Groq Whisper (`whisper-large-v3`) through `/api/transcribe`.
- English/Hindi/Telugu/Gujarati are passed as language hints. Speech transcription accuracy varies by language, accent, recording quality, and model support.
- Read-aloud uses gTTS for English (`en`), Hindi (`hi`), Telugu (`te`) and Gujarati (`gu`) through `/api/tts`, with browser speech synthesis as a fallback.
- gTTS needs an internet connection. Browser microphone access should be allowed. Use Chrome and `http://127.0.0.1:5000` on the same computer.
- Groq Whisper and gTTS have separate service limits/availability. Voice input sends recorded audio to Groq for transcription. Do not record sensitive audio without permission.
- Dark theme is applied to the UI.


## Fast live read-aloud (updated)

The chat now uses `/api/chat/stream` to stream generated text to the browser instead of waiting for the complete answer. The browser starts speaking sentence-sized chunks as they arrive, so it does not wait for the remote MP3 text-to-speech request. This removes the previous long delay caused by generating a complete audio file first.

For the fastest read-aloud, use an up-to-date Chrome or Edge browser. Speech playback uses the browser/operating-system voices for the selected language. If Hindi, Telugu, or Gujarati is silent or pronounced incorrectly, install/enable that language's speech voice in your operating system's language/speech settings. The availability of these voices depends on the device; the project cannot install them automatically.


## Multilingual voice fix

Read-aloud now requests language-specific audio from the server's gTTS endpoint for each streamed sentence/chunk (`en`, `hi`, `te`, or `gu`) and queues the audio in order. It no longer relies on the operating system's browser speech voices for Telugu, Hindi, and Gujarati, which may be missing and can cause those languages to be read with an English voice. Choose the desired spoken reply language in the **Response Language** selector on the right. The **Speak Hindi/Telugu/Gujarati** selector beside the microphone is only for voice-input transcription.


## Language-selection and response-language fix

- The response-language selector on the right has priority.
- If it is set to Auto-detect, the frontend detects native Hindi/Telugu/Gujarati script and common Romanized phrases. The speech-input dropdown beside the microphone is used as a fallback language when no text signal is found.
- The server prompt explicitly requires native-script Hindi, Telugu, or Gujarati, including for Romanized input, and says the latest user message overrides the prior conversation's language.
- Speech chunks are split at sentence boundaries and queued in order. The first chunk starts TTS before the full reply is complete; each chunk still needs a network request to gTTS, so playback latency depends on internet speed.


## Final voice and language reliability patch (2026-10-29)

Audit fixes applied:
- Auto language detection is performed on the server too, with native-script and expanded Romanized phrase checks.
- An explicitly chosen response language wins over automatic detection and is passed through to both the model prompt and TTS.
- The stream speaks at a short phrase boundary (roughly 55 characters) if punctuation has not arrived, rather than waiting indefinitely for sentence punctuation.
- TTS queue processing no longer depends on the browser having `speechSynthesis`; language-specific gTTS audio is the primary speech path.
- TTS errors are shown in the voice status instead of being overwritten by the chat-completion status.
- The TTS endpoint uses in-memory audio bytes instead of temporary files and dynamically registered `after_request` handlers.
- The script URL includes a cache-busting version so the browser is less likely to keep running an older `app.js`.

Important limitation: gTTS requires an internet connection and has network/service latency. This code can start requesting audio before the full answer is generated, but cannot guarantee zero delay. If the TTS service is unreachable, the UI should show an error rather than silently pretending it is speaking.

## Machine-learning evaluation (TF-IDF + Logistic Regression)

The project includes an additional, locally trained text-classification experiment. It does **not** fine-tune GPT-OSS-20B or Whisper. It trains two small classifiers from the included educational CSV files:

- Intent classification: `multilingual_intent_dataset.csv` (`train` / `test` split)
- Language-label classification: `language_detection_dataset.csv` (`train` / `test` split)

Install dependencies with `pip install -r requirements.txt`, then run:

```bash
python train_evaluate.py
```

The script prints accuracy, weighted precision/recall/F1 and confusion matrices. It saves model artifacts in `artifacts/` and detailed metrics in `artifacts/evaluation_results.json`. You can also run the evaluation from the app with `POST /api/evaluation/run`, and test a classifier with `POST /api/ml/predict` using JSON such as `{"task":"intent","text":"Help me prepare for my exam"}`. Use `task: "language"` for language-label classification.

**Interpretation warning:** the included CSV files are synthetic/curated educational examples. Scores are only results on their small held-out splits and must not be presented as real-world accuracy.

## Optional MySQL persistence

1. Start MySQL (for example through XAMPP or MySQL Workbench).
2. Run `schema.sql` in phpMyAdmin or MySQL Workbench. It creates the `polylingo` database and tables for conversations, messages and evaluation runs.
3. Copy `.env.example` to `.env` and set `MYSQL_HOST`, `MYSQL_PORT`, `MYSQL_DATABASE`, `MYSQL_USER`, and `MYSQL_PASSWORD` alongside your Groq settings.
4. Install dependencies and restart Flask.
5. Check `http://127.0.0.1:5000/api/db/status`. A successful connection returns `configured: true` and `connected: 1`.

The chat interface sends a conversation ID with each request. Completed streamed exchanges are saved in MySQL when configured. If MySQL is unavailable, the chatbot still works and logs that persistence was skipped. Retrieve a saved conversation with `GET /api/history/<conversation_id>`.

Never commit `.env` or share your real API keys. Keep `.env` private.
