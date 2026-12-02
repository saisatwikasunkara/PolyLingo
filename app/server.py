import os
import io
import logging
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from flask import Flask, jsonify, render_template, request, send_file
from groq import Groq, APIError
from gtts import gTTS
import uuid

from db import save_exchange, save_evaluation, database_status
from ml.evaluation import run_evaluation, load_classifier

ROOT = Path(__file__).resolve().parent.parent
load_dotenv(ROOT / ".env", override=True)

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

GROQ_API_KEY = os.getenv("GROQ_API_KEY", "").strip()
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b").strip()
GROQ_STT_MODEL = os.getenv("GROQ_STT_MODEL", "whisper-large-v3").strip()
PORT = int(os.getenv("PORT", "5000"))

client = Groq(api_key=GROQ_API_KEY) if GROQ_API_KEY else None

app = Flask(
    __name__,
    template_folder=str(ROOT / "templates"),
    static_folder=str(ROOT / "static"),
    static_url_path="/static",
)
app.config["MAX_CONTENT_LENGTH"] = 25 * 1024 * 1024


def language_instruction(language):
    """Return an explicit instruction so the model does not default to English."""
    language_rules = {
        "en": "Reply only in natural English.",
        "hi": "Reply in Hindi using Devanagari script. Do not answer in English or Hinglish unless the user explicitly asks for a translation or mixed-language answer.",
        "te": "Reply in Telugu using Telugu script. Do not answer in English or Romanized Telugu unless the user explicitly asks for it.",
        "gu": "Reply in Gujarati using Gujarati script. Do not answer in English or Romanized Gujarati unless the user explicitly asks for it.",
        "auto": "Identify the language of the latest user message, including Romanized Hindi, Telugu, and Gujarati. Reply in that same language. If the latest message is Romanized Hindi, reply in Hindi script; if Romanized Telugu, reply in Telugu script; if Romanized Gujarati, reply in Gujarati script. Do not default to English merely because the user used Latin letters. Only use English if the latest user message is English.",
    }
    return language_rules.get(str(language), language_rules["auto"])


def generate_reply(message, history=None, language="auto"):
    if client is None:
        raise RuntimeError("GROQ_API_KEY is missing. Add it to the .env file.")

    language_names = {
        "auto": "automatically detect the user's language",
        "en": "English",
        "hi": "Hindi",
        "te": "Telugu",
        "gu": "Gujarati",
    }
    preferred_language = language_names.get(str(language), "automatically detect the user's language")
    messages = [{
        "role": "system",
        "content": (
            "You are PolyLingo, a friendly multilingual AI companion. "
            "Understand English, Hindi, Telugu, Gujarati, transliterated Indian languages, "
            "and code-mixed messages. The latest user message determines the response language; "
            "do not let older conversation turns override it. "
            f"{language_instruction(language)} Preferred response language: {preferred_language}. "
            "Keep the answer focused and conversational unless the user asks for detail."
        ),
    }]

    if isinstance(history, list):
        for item in history[-10:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content", item.get("text", ""))
            if role in ("user", "assistant") and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content.strip()})

    messages.append({"role": "user", "content": message})
    result = client.chat.completions.create(
        model=GROQ_MODEL,
        messages=messages,
        temperature=0.7,
        max_tokens=1024,
    )
    answer = result.choices[0].message.content
    if not answer:
        raise RuntimeError("The AI returned an empty response.")
    return answer, GROQ_MODEL


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/chat", methods=["POST"])
def chat():
    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    history = payload.get("history", [])
    language = payload.get("language", "auto")
    conversation_id = str(payload.get("conversation_id") or uuid.uuid4())[:64]

    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "Please enter a message."}), 400
    try:
        answer, model = generate_reply(message.strip(), history, language)
        try:
            save_exchange(conversation_id, message.strip(), answer, str(language))
        except Exception:
            logger.info("MySQL persistence skipped or unavailable", exc_info=True)
        return jsonify({"reply": answer, "answer": answer, "response": answer, "model": model, "conversation_id": conversation_id})
    except APIError as exc:
        logger.exception("Groq API request failed")
        status = getattr(exc, "status_code", None)
        if status == 401:
            error = "Groq rejected the API key. Check GROQ_API_KEY in .env."
        elif status == 429:
            error = "Groq rate limit or quota reached. Check your Groq account limits."
        else:
            error = "Groq request failed. Check the API key, model name, and account limits."
        return jsonify({"error": error}), 502
    except Exception:
        logger.exception("Chat request failed")
        return jsonify({"error": "PolyLingo could not answer. Check the VS Code terminal."}), 500



@app.route("/api/chat/stream", methods=["POST"])
def chat_stream():
    """Stream generated tokens so the UI can display and speak them immediately."""
    from flask import Response, stream_with_context

    payload = request.get_json(silent=True) or {}
    message = payload.get("message", "")
    history = payload.get("history", [])
    language = payload.get("language", "auto")
    conversation_id = str(payload.get("conversation_id") or uuid.uuid4())[:64]

    if not isinstance(message, str) or not message.strip():
        return jsonify({"error": "Please enter a message."}), 400
    if client is None:
        return jsonify({"error": "GROQ_API_KEY is missing. Add it to the .env file."}), 503

    language_names = {
        "auto": "automatically detect the user's language",
        "en": "English",
        "hi": "Hindi",
        "te": "Telugu",
        "gu": "Gujarati",
    }
    preferred_language = language_names.get(str(language), "automatically detect the user's language")
    messages = [{
        "role": "system",
        "content": (
            "You are PolyLingo, a friendly multilingual AI companion. "
            "Understand English, Hindi, Telugu, Gujarati, transliterated Indian languages, "
            "and code-mixed messages. The latest user message determines the response language; "
            "do not let older conversation turns override it. "
            f"{language_instruction(language)} Preferred response language: {preferred_language}. "
            "Keep spoken answers clear and concise. Avoid Markdown tables, headings, and long lists "
            "unless the user requests them, because answers are read aloud."
        ),
    }]
    if isinstance(history, list):
        for item in history[-10:]:
            if not isinstance(item, dict):
                continue
            role = item.get("role")
            content = item.get("content", item.get("text", ""))
            if role in ("user", "assistant") and isinstance(content, str) and content.strip():
                messages.append({"role": role, "content": content.strip()})
    messages.append({"role": "user", "content": message.strip()})

    try:
        stream = client.chat.completions.create(
            model=GROQ_MODEL,
            messages=messages,
            temperature=0.7,
            max_tokens=768,
            stream=True,
        )
    except APIError:
        logger.exception("Groq streaming request failed")
        return jsonify({"error": "Groq request failed. Check your API key, model name, and usage limits."}), 502
    except Exception:
        logger.exception("Could not start Groq stream")
        return jsonify({"error": "PolyLingo could not start a response. Check the VS Code terminal."}), 500

    @stream_with_context
    def generate():
        collected = []
        try:
            for chunk in stream:
                delta = chunk.choices[0].delta if chunk.choices else None
                content = getattr(delta, "content", None) if delta else None
                if content:
                    collected.append(content)
                    yield content
            full_answer = "".join(collected).strip()
            if full_answer:
                try:
                    save_exchange(conversation_id, message.strip(), full_answer, str(language))
                except Exception:
                    logger.info("MySQL persistence skipped or unavailable", exc_info=True)
        except Exception:
            logger.exception("Groq stream interrupted")
            yield "\n\n[PolyLingo: response stream interrupted. Please try again.]"

    response = Response(generate(), mimetype="text/plain; charset=utf-8")
    response.headers["Cache-Control"] = "no-cache, no-transform"
    response.headers["X-Accel-Buffering"] = "no"
    return response

@app.route("/api/transcribe", methods=["POST"])
def transcribe():
    """Transcribe browser-recorded audio with Groq Whisper."""
    if client is None:
        return jsonify({"error": "GROQ_API_KEY is missing in .env."}), 503
    audio = request.files.get("audio")
    if audio is None or not audio.filename:
        return jsonify({"error": "No audio was received. Please record again."}), 400

    language = request.form.get("language", "auto")
    # Whisper language hints use ISO-639-1 codes. Omit the hint for auto detection.
    supported_hints = {"en", "hi", "te", "gu"}
    kwargs = {"model": GROQ_STT_MODEL, "file": (audio.filename, audio.stream), "response_format": "json"}
    if language in supported_hints:
        kwargs["language"] = language

    try:
        result = client.audio.transcriptions.create(**kwargs)
        transcript = (getattr(result, "text", "") or "").strip()
        if not transcript:
            return jsonify({"error": "No speech was detected. Try speaking closer to the microphone."}), 422
        return jsonify({"text": transcript})
    except APIError:
        logger.exception("Groq transcription failed")
        return jsonify({"error": "Voice transcription failed. Check Groq model access and usage limits."}), 502
    except Exception:
        logger.exception("Transcription failed")
        return jsonify({"error": "Could not transcribe audio. Check the VS Code terminal."}), 500


@app.route("/api/tts", methods=["POST"])
def text_to_speech():
    """Generate language-specific speech audio for English, Hindi, Telugu, and Gujarati."""
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    language = payload.get("language", "en")
    lang_codes = {"auto": "en", "en": "en", "hi": "hi", "te": "te", "gu": "gu"}

    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "No text supplied for speech."}), 400
    if language not in lang_codes:
        return jsonify({"error": "Unsupported speech language."}), 400

    # Keep each request small because the client queues short speech chunks.
    text = text.strip()[:700]
    try:
        audio_bytes = io.BytesIO()
        gTTS(text=text, lang=lang_codes[language], slow=False).write_to_fp(audio_bytes)
        audio_bytes.seek(0)
        return send_file(
            audio_bytes,
            mimetype="audio/mpeg",
            as_attachment=False,
            download_name="polylingo_reply.mp3",
            conditional=False,
        )
    except Exception:
        logger.exception("Multilingual TTS failed")
        return jsonify({
            "error": f"Could not generate {language} speech. Check internet access and try again."
        }), 502


@app.route("/api/evaluation/run", methods=["POST"])
def evaluation_run():
    """Train/evaluate the local TF-IDF classifiers on the CSV train/test splits."""
    try:
        results = run_evaluation()
        for experiment in results["experiments"]:
            try:
                save_evaluation(experiment)
            except Exception:
                logger.info("Evaluation ran, but MySQL result storage is unavailable", exc_info=True)
        return jsonify(results)
    except Exception as exc:
        logger.exception("Model evaluation failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/ml/predict", methods=["POST"])
def ml_predict():
    payload = request.get_json(silent=True) or {}
    text = payload.get("text", "")
    task = payload.get("task", "intent")
    if not isinstance(text, str) or not text.strip():
        return jsonify({"error": "Please provide text to classify."}), 400
    try:
        model = load_classifier(task)
        prediction = str(model.predict([text.strip()])[0])
        probabilities = model.predict_proba([text.strip()])[0]
        confidence = float(max(probabilities))
        return jsonify({"task": task, "prediction": prediction, "model": "TF-IDF + Logistic Regression", "confidence": round(confidence, 4), "note": "Confidence is not the same as verified prediction accuracy."})
    except Exception as exc:
        logger.exception("ML prediction failed")
        return jsonify({"error": str(exc)}), 500


@app.route("/api/history/<conversation_id>", methods=["GET"])
def conversation_history(conversation_id):
    """Retrieve saved messages for a conversation from MySQL."""
    try:
        from db import connection
        with connection() as conn:
            with conn.cursor() as cur:
                cur.execute(
                    "SELECT role, message_text, created_at FROM messages WHERE conversation_id=%s ORDER BY message_id",
                    (conversation_id,),
                )
                rows = cur.fetchall()
        for row in rows:
            if row.get("created_at"):
                row["created_at"] = row["created_at"].isoformat()
        return jsonify({"conversation_id": conversation_id, "messages": rows})
    except Exception as exc:
        return jsonify({"error": str(exc)}), 503


@app.route("/api/db/status", methods=["GET"])
def db_status():
    try:
        return jsonify({"configured": True, **database_status()})
    except Exception as exc:
        return jsonify({"configured": False, "error": str(exc)}), 503


@app.route("/api/health", methods=["GET"])
def health():
    return jsonify({
        "status": "ok",
        "provider": "Groq",
        "configured": bool(GROQ_API_KEY),
        "model": GROQ_MODEL,
        "speech_to_text_model": GROQ_STT_MODEL,
        "features": ["chat", "groq-whisper-transcription", "gtts-multilingual-tts", "tfidf-logistic-regression-evaluation", "optional-mysql-persistence"],
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=PORT, debug=True)
