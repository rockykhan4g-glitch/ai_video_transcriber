# AI Video Transcriber — Premium V1

A responsive multilingual video-to-text web app with a PWA install experience and an optional Capacitor Android wrapper.

## Features
- Upload MP4, MOV, WEBM, M4V or MKV videos, up to 5 minutes.
- Audio extraction with FFmpeg; server-side transcription API call.
- Multilingual transcription with automatic language detection (provider-dependent).
- Optional speaker diarization and timed segments.
- Copy transcript; download TXT and SRT.
- API key stays on the server. Uploaded video/audio files are deleted after processing.

## Important provider limitation
The default speaker-label mode uses `gpt-4o-transcribe-diarize`, which the current provider documentation marks as deprecated and scheduled to shut down on **February 26, 2027**. The normal `gpt-transcribe` model is the recommended file-transcription path and detects languages, but the documented diarization and timestamp features currently use legacy models. Keep the model names configurable in `.env`, test with your target languages, and update the adapter when the provider releases a supported replacement. Speaker labels and timestamps are estimates, not guaranteed identity recognition.

## Requirements
- Python 3.10+
- FFmpeg + ffprobe installed and available in PATH
- An API key with billing/usage enabled for the chosen transcription provider
- HTTPS hosting for production and Android installation

## Deploy on GitHub + Railway
1. Create a private GitHub repository and upload the contents of this project (including `Dockerfile`).
2. In Railway, create a project and choose **Deploy from GitHub repo**.
3. Select the repository. Railway detects the root `Dockerfile`; it installs FFmpeg and runs Gunicorn.
4. In the Railway service **Variables** tab, add:
   - `OPENAI_API_KEY` = your secret API key
   - `MAX_VIDEO_SECONDS` = `300`
   - `MAX_UPLOAD_MB` = `100`
   - `OPENAI_DIARIZE_MODEL` = `gpt-4o-transcribe-diarize`
   - `OPENAI_TRANSCRIBE_MODEL` = `gpt-transcribe`
5. Deploy, then open **Settings → Networking → Generate Domain**.
6. Test `https://YOUR-RAILWAY-DOMAIN/api/health`; it should return `{"ok":true,...}`.

Do not upload `.env` or commit API keys to GitHub. Railway provides HTTPS public domains. Uploaded files are temporary and deleted after processing; no persistent volume is needed for this starter.

## Run locally
```bash
python -m venv .venv
# Windows: .venv\Scripts\activate
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
# Edit .env and set OPENAI_API_KEY
python app.py
```
Open http://localhost:8000

Install FFmpeg:
- Windows: install FFmpeg and add its `bin` folder to PATH.
- macOS: `brew install ffmpeg`
- Debian/Ubuntu: `sudo apt install ffmpeg`

## Android
This project is a PWA and can be installed from Chrome's menu after deploying it over HTTPS. For a store-style APK wrapper:
1. Install Node.js LTS and Android Studio.
2. In `android/`, run `npm install`.
3. Set `server.url` in `android/capacitor.config.json` to your deployed HTTPS URL.
4. Run `npx cap add android` (first time), then `npx cap sync android`, then `npx cap open android`.
5. Build the APK from Android Studio. The APK is a client shell; the Flask backend must remain deployed online.

Do not put the API key in the Android app. The app calls your HTTPS backend.

## Production deployment
Deploy `app.py`, `web/`, and requirements to a Python host that supports FFmpeg. Add environment variables from `.env.example` in the host dashboard. Use a persistent HTTPS domain, request limits, authentication/rate limiting, and a privacy notice before accepting public uploads. Configure reverse-proxy upload limits to at least your chosen `MAX_UPLOAD_MB`.

## Export
- TXT contains the complete transcript.
- SRT is generated from timed segments. If speaker mode is off or the provider returns no segments, SRT export will contain a single full-duration subtitle.

## Privacy and security
- Uploaded media is processed temporarily and removed from the server after the request.
- Do not upload recordings unless you have permission from the people recorded.
- For public production, add user authentication, per-user quotas, rate limits, malware scanning, and a retention policy. This starter intentionally does not store a permanent transcript history.
