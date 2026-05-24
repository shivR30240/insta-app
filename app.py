import os
import re
import tempfile
import traceback
from flask import Flask, request, jsonify, render_template
import instaloader
import yt_dlp
import whisper
# Add this near the top of app.py, after the imports

os.environ["PATH"] += os.pathsep + r"C:\ffmpeg\bin"

app = Flask(__name__)

# Load whisper model once at startup (small model for speed)
print("Loading Whisper model...")
whisper_model = whisper.load_model("base")
print("Whisper model loaded.")


def extract_shortcode(url):
    """Extract Instagram shortcode from URL."""
    patterns = [
        r"instagram\.com/(?:p|reel|reels|tv)/([A-Za-z0-9_-]+)",
        r"instagr\.am/(?:p|reel|tv)/([A-Za-z0-9_-]+)",
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
    return None


def is_reel_url(url):
    return bool(re.search(r"instagram\.com/(?:reel|reels|tv)/", url))


def get_post_info(shortcode):
    """Use instaloader to fetch post metadata (caption, type)."""
    L = instaloader.Instaloader()
    post = instaloader.Post.from_shortcode(L.context, shortcode)
    return post


def transcribe_reel(url):
    """Download reel audio via yt-dlp and transcribe with Whisper."""
    with tempfile.TemporaryDirectory() as tmpdir:
        audio_path = os.path.join(tmpdir, "audio.%(ext)s")
        ydl_opts = {
            "format": "bestaudio/best",
            "outtmpl": audio_path,
            "quiet": True,
            "no_warnings": True,
            "postprocessors": [
                {
                    "key": "FFmpegExtractAudio",
                    "preferredcodec": "mp3",
                    "preferredquality": "128",
                }
            ],
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])

        # Find the downloaded mp3
        mp3_file = None
        for f in os.listdir(tmpdir):
            if f.endswith(".mp3"):
                mp3_file = os.path.join(tmpdir, f)
                break

        if not mp3_file:
            raise FileNotFoundError("Audio file not found after download.")

        result = whisper_model.transcribe(mp3_file)
        return result["text"].strip()


@app.route("/")
def index():
    return render_template("index.html")


@app.route("/analyze", methods=["POST"])
def analyze():
    data = request.get_json()
    url = data.get("url", "").strip()

    if not url:
        return jsonify({"error": "No URL provided."}), 400

    shortcode = extract_shortcode(url)
    if not shortcode:
        return jsonify({"error": "Invalid Instagram URL. Please paste a valid post or reel URL."}), 400

    try:
        post = get_post_info(shortcode)
        caption = post.caption or "(No caption)"
        media_type = post.typename  # GraphImage, GraphVideo, GraphSidecar

        result = {
            "caption": caption,
            "media_type": media_type,
            "is_reel": False,
            "transcript": None,
        }

        # If it's a video/reel, transcribe audio
        if media_type == "GraphVideo" or is_reel_url(url):
            result["is_reel"] = True
            try:
                transcript = transcribe_reel(url)
                result["transcript"] = transcript if transcript else "(No speech detected)"
            except Exception as e:
                result["transcript"] = f"(Transcription failed: {str(e)})"

        return jsonify(result)

    except instaloader.exceptions.LoginRequiredException:
        return jsonify({
            "error": "Instagram requires login to view this post. Try a public post URL."
        }), 403
    except instaloader.exceptions.PostChangedException:
        return jsonify({"error": "Post not found or has been deleted."}), 404
    except Exception as e:
        traceback.print_exc()
        return jsonify({"error": f"Something went wrong: {str(e)}"}), 500


if __name__ == "__main__":
    app.run(debug=True, port=5000)
