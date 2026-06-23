import os
import sys
import yt_dlp

# Set path for ffmpeg
backend_dir = os.path.dirname(os.path.abspath(__file__))
# Let's go one parent up if we are in scratch
if os.path.basename(backend_dir) == 'scratch':
    backend_dir = os.path.dirname(backend_dir)
bin_dir = os.path.join(backend_dir, "bin")
os.environ["PATH"] = bin_dir + os.pathsep + os.environ.get("PATH", "")

video_id = "1a5nyrMtRsk"
url = f"https://www.youtube.com/watch?v={video_id}"

temp_dir = os.path.join(backend_dir, "data")
os.makedirs(temp_dir, exist_ok=True)
output_template = os.path.join(temp_dir, f"temp_audio_test_{video_id}")
audio_path = f"{output_template}.mp3"

if os.path.exists(audio_path):
    try:
        os.remove(audio_path)
    except:
        pass

def my_progress_hook(d):
    if d['status'] == 'finished':
        print(f"[HOOK] Download completed (temp file: {d.get('filename')})")

def my_postprocessor_hook(d):
    # d keys can include: status, postprocessor, filename
    print(f"[HOOK] Postprocessor status: {d.get('status')} for PP: {d.get('postprocessor')}")

ydl_opts = {
    'format': 'bestaudio/best',
    'postprocessors': [{
        'key': 'FFmpegExtractAudio',
        'preferredcodec': 'mp3',
        'preferredquality': '192',
    }],
    'outtmpl': output_template,
    'quiet': True,
    'no_warnings': True,
    'nocheckcertificate': True,
    'progress_hooks': [my_progress_hook],
    'postprocessor_hooks': [my_postprocessor_hook]
}

print("Starting yt-dlp download...")
with yt_dlp.YoutubeDL(ydl_opts) as ydl:
    ydl.download([url])
print("yt-dlp run completed.")
if os.path.exists(audio_path):
    print("MP3 file exists!")
    os.remove(audio_path)
