# InstaLens — Instagram Media Analyzer

A Flask app that extracts captions from Instagram posts and transcribes audio from Reels using OpenAI Whisper.

## Setup

### 1. Install Dependencies

```bash
pip install -r requirements.txt
```

> **Note:** Whisper requires `ffmpeg` for audio processing.
> - macOS: `brew install ffmpeg`
> - Ubuntu/Debian: `sudo apt install ffmpeg`
> - Windows: Download from https://ffmpeg.org/download.html and add to PATH

### 2. Run the App

```bash
python app.py
```

Then open your browser at: **http://localhost:5000**

---

## How It Works

| Feature | How |
|---|---|
| Caption extraction | `instaloader` fetches public post metadata |
| Reel transcription | `yt-dlp` downloads the audio, `Whisper (base model)` transcribes it |

## Notes

- Only **public** Instagram posts and Reels are supported.
- The first request may be slow as Whisper downloads the model (~140MB for `base`).
- For faster (but less accurate) results, change `whisper.load_model("base")` to `"tiny"` in `app.py`.
- For better accuracy, use `"small"` or `"medium"` (slower).

## Troubleshooting

- **LoginRequiredException** – The post is private or Instagram rate-limited you. Try a different public post.
- **Transcription failed** – Make sure `ffmpeg` is installed and in your PATH.
- **Slow on first run** – Whisper downloads the model on first use (~140MB).
