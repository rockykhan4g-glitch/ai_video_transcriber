import os, tempfile, subprocess, uuid
from pathlib import Path
from flask import Flask, request, jsonify, send_from_directory
from werkzeug.utils import secure_filename
from werkzeug.exceptions import RequestEntityTooLarge
from dotenv import load_dotenv
from openai import OpenAI

load_dotenv()
BASE = Path(__file__).resolve().parent
WEB = BASE / "web"
UPLOAD_LIMIT = int(os.getenv("MAX_UPLOAD_MB", "100")) * 1024 * 1024
MAX_SECONDS = int(os.getenv("MAX_VIDEO_SECONDS", "300"))
ALLOWED = {".mp4", ".mov", ".webm", ".m4v", ".mkv"}

app = Flask(__name__, static_folder=None)
app.config["MAX_CONTENT_LENGTH"] = UPLOAD_LIMIT

def get_client():
    key = os.getenv("OPENAI_API_KEY", "").strip()
    if not key:
        raise RuntimeError("OPENAI_API_KEY is not configured on the server.")
    return OpenAI(api_key=key)

def probe_duration(path):
    cmd = ["ffprobe", "-v", "error", "-show_entries", "format=duration",
           "-of", "default=noprint_wrappers=1:nokey=1", str(path)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=30)
    if p.returncode != 0:
        raise ValueError("ভিডিও ফাইলটি পড়া যাচ্ছে না।")
    return float(p.stdout.strip())

def extract_audio(video_path, audio_path):
    cmd = ["ffmpeg", "-y", "-i", str(video_path), "-vn", "-ac", "1",
           "-ar", "16000", "-b:a", "64k", str(audio_path)]
    p = subprocess.run(cmd, capture_output=True, text=True, timeout=120)
    if p.returncode != 0:
        raise ValueError("ভিডিও থেকে অডিও বের করা যায়নি।")
    if audio_path.stat().st_size > 25 * 1024 * 1024:
        raise ValueError("অডিও ২৫ MB-এর বেশি। ছোট/কম বিটরেটের ভিডিও ব্যবহার করুন।")

def to_seconds(value):
    return max(0.0, float(value or 0))

@app.get("/")
def home():
    return send_from_directory(WEB, "index.html")

@app.get("/<path:path>")
def static_files(path):
    target = WEB / path
    if target.is_file():
        return send_from_directory(WEB, path)
    return jsonify({"error": "Not found"}), 404

@app.get("/api/health")
def health():
    return jsonify({"ok": True, "max_seconds": MAX_SECONDS})

@app.post("/api/transcribe")
def transcribe():
    if "video" not in request.files:
        return jsonify({"error": "ভিডিও ফাইল নির্বাচন করুন।"}), 400
    upload = request.files["video"]
    if not upload.filename:
        return jsonify({"error": "ফাইলের নাম পাওয়া যায়নি।"}), 400

    ext = Path(secure_filename(upload.filename)).suffix.lower()
    if ext not in ALLOWED:
        return jsonify({"error": "MP4, MOV, WEBM, M4V অথবা MKV ফাইল দিন।"}), 400

    # Never trust the client-provided MIME type or filename.
    work = Path(tempfile.mkdtemp(prefix="transcribe_"))
    video_path = work / f"{uuid.uuid4().hex}{ext}"
    audio_path = work / f"{uuid.uuid4().hex}.mp3"
    try:
        upload.save(video_path)
        duration = probe_duration(video_path)
        if duration <= 0 or duration > MAX_SECONDS:
            return jsonify({"error": f"ভিডিও সর্বোচ্চ {MAX_SECONDS // 60} মিনিট হতে পারবে।",
                            "duration": duration}), 400

        extract_audio(video_path, audio_path)
        client = get_client()
        mode = request.form.get("mode", "speaker").lower()
        # The diarization endpoint currently uses the legacy model. Keep the model
        # configurable because the provider may change availability/model names.
        if mode == "speaker":
            model = os.getenv("OPENAI_DIARIZE_MODEL", "gpt-4o-transcribe-diarize")
            with audio_path.open("rb") as f:
                result = client.audio.transcriptions.create(
                    model=model,
                    file=f,
                    response_format="diarized_json",
                    chunking_strategy="auto"
                )
            raw = result.model_dump() if hasattr(result, "model_dump") else dict(result)
            segments = []
            for item in raw.get("segments", []) or []:
                segments.append({
                    "start": to_seconds(item.get("start")),
                    "end": to_seconds(item.get("end")),
                    "speaker": item.get("speaker") or item.get("speaker_id") or "Speaker",
                    "text": item.get("text", "")
                })
            transcript = raw.get("text") or " ".join(x["text"] for x in segments)
            language = raw.get("language") or "Auto-detected"
        else:
            model = os.getenv("OPENAI_TRANSCRIBE_MODEL", "gpt-transcribe")
            with audio_path.open("rb") as f:
                result = client.audio.transcriptions.create(model=model, file=f)
            transcript = getattr(result, "text", str(result))
            segments = []
            language = "Auto-detected"

        return jsonify({
            "id": uuid.uuid4().hex,
            "filename": secure_filename(upload.filename),
            "duration": duration,
            "language": language,
            "text": transcript,
            "segments": segments,
            "speaker_detection": mode == "speaker",
            "note": "AI-generated transcript and speaker labels may contain errors. Review before publishing."
        })
    except subprocess.TimeoutExpired:
        return jsonify({"error": "ভিডিও প্রসেস করতে বেশি সময় লাগছে। ছোট ফাইল দিয়ে চেষ্টা করুন।"}), 408
    except Exception as exc:
        app.logger.exception("Transcription failed")
        message = str(exc)
        if "authentication" in message.lower() or "api key" in message.lower():
            message = "সার্ভারের AI API key যাচাই করা যায়নি।"
        return jsonify({"error": message[:500]}), 500
    finally:
        # Remove uploaded media even when transcription fails.
        for item in work.glob("*"):
            try: item.unlink()
            except OSError: pass
        try: work.rmdir()
        except OSError: pass

@app.errorhandler(RequestEntityTooLarge)
def too_large(_):
    return jsonify({"error": f"আপলোড সীমা {UPLOAD_LIMIT // (1024*1024)} MB।"}), 413

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.getenv("PORT", "8000")), debug=False)
