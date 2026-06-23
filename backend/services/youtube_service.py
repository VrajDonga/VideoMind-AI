import os
import sys
import re
import httpx
import logging
from typing import Optional, Dict
import yt_dlp
# pyrefly: ignore [missing-import]
import whisper
# pyrefly: ignore [missing-import]
from youtube_transcript_api import YouTubeTranscriptApi

logger = logging.getLogger(__name__)

# Setup PATH to include local backend/bin directory containing FFmpeg/FFprobe
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR = os.path.join(BACKEND_DIR, "bin")
if BIN_DIR not in os.environ.get("PATH", ""):
    os.environ["PATH"] = BIN_DIR + os.pathsep + os.environ.get("PATH", "")

def extract_video_id(url: str) -> Optional[str]:
    """
    Extracts the 11-character YouTube video ID from various YouTube URL formats.
    """
    if not url:
        return None
    url = url.strip()
    patterns = [
        r"(?:v=|\/v\/|embed\/|youtu\.be\/|shorts\/|live\/|\/e\/|watch\?v=)([^#\&\?]{11})",
        r"youtube\.com\/watch\?.*v=([^#\&\?]{11})",
        r"youtu\.be\/([^#\&\?]{11})",
        r"youtube\.com\/embed\/([^#\&\?]{11})",
        r"youtube\.com\/v\/([^#\&\?]{11})",
        r"youtube\.com\/live\/([^#\&\?]{11})"
    ]
    for pattern in patterns:
        match = re.search(pattern, url)
        if match:
            return match.group(1)
            
    # Fallback: check if the string itself is exactly an 11-character YouTube video ID
    if len(url) == 11 and re.match(r"^[a-zA-Z0-9_-]{11}$", url):
        return url
    return None

def parse_iso_duration(duration_str: str) -> int:
    """
    Parses ISO 8601 duration (e.g. PT1H2M34S, PT45S) and returns total seconds.
    """
    if not duration_str:
        return 0
    pattern = re.compile(r'PT(?:(\d+)H)?(?:(\d+)M)?(?:(\d+)S)?')
    match = pattern.match(duration_str)
    if not match:
        return 0
    hours = int(match.group(1)) if match.group(1) else 0
    minutes = int(match.group(2)) if match.group(2) else 0
    seconds = int(match.group(3)) if match.group(3) else 0
    return hours * 3600 + minutes * 60 + seconds

async def fetch_youtube_metadata(url: str) -> Dict[str, any]:
    video_id = extract_video_id(url)
    if not video_id:
        raise ValueError("Invalid YouTube URL.")
    
    # Standard fallback values
    title = None
    channel_name = None
    thumbnail = f"https://img.youtube.com/vi/{video_id}/maxresdefault.jpg"
    duration = 0
    published_date = None
    description = ""
    
    oembed_url = f"https://www.youtube.com/oembed?url=https://www.youtube.com/watch?v={video_id}&format=json"
    
    async with httpx.AsyncClient() as client:
        try:
            # Query official oEmbed for title, channel, and thumbnail first
            res = await client.get(oembed_url, timeout=5.0)
            if res.status_code == 200:
                data = res.json()
                title = data.get("title")
                channel_name = data.get("author_name")
                if data.get("thumbnail_url"):
                    thumbnail = data.get("thumbnail_url")
        except Exception as e:
            print(f"[YouTube Service] oEmbed fetch failed: {e}")
            
        # Scraping watch page for duration, upload date, and description
        watch_url = f"https://www.youtube.com/watch?v={video_id}"
        try:
            headers = {
                "User-Agent": "Mozilla/5.0 (Windows NT 10.0; Win64; x64) AppleWebKit/537.36 (KHTML, like Gecko) Chrome/120.0.0.0 Safari/537.36",
                "Accept-Language": "en-US,en;q=0.9"
            }
            res = await client.get(watch_url, headers=headers, timeout=5.0)
            if res.status_code == 200:
                html = res.text
                
                if not title:
                    title_match = re.search(r'<meta name="title" content="([^"]+)"', html)
                    if title_match:
                        title = title_match.group(1)
                
                desc_match = re.search(r'<meta name="description" content="([^"]+)"', html)
                if desc_match:
                    description = desc_match.group(1)
                
                duration_match = re.search(r'<meta itemprop="duration" content="([^"]+)"', html)
                if duration_match:
                    duration = parse_iso_duration(duration_match.group(1))
                
                date_match = re.search(r'<meta itemprop="datePublished" content="([^"]+)"', html)
                if not date_match:
                    date_match = re.search(r'<meta itemprop="uploadDate" content="([^"]+)"', html)
                if date_match:
                    published_date = date_match.group(1)
        except Exception as e:
            print(f"[YouTube Service] Scraping watch page failed: {e}")
            
    # Apply defaults if anything is missing
    if not title:
        title = f"YouTube Video {video_id}"
    if not channel_name:
        channel_name = "Unknown Channel"
    if not published_date:
        published_date = "Unknown Date"
    if not description:
        description = "No description available."
        
    return {
        "title": title,
        "channel_name": channel_name,
        "thumbnail": thumbnail,
        "duration": duration,
        "published_date": published_date,
        "description": description,
        "video_id": video_id
    }

def translate_to_english_via_gemini(text: str) -> str:
    """
    Translates a non-English transcript to English using the Gemini API.
    """
    if not text or not text.strip():
        return text
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        logger.warning("GEMINI_API_KEY environment variable is missing. Cannot translate transcript.")
        return text

    url = f"https://generativelanguage.googleapis.com/v1/models/gemini-2.5-flash:generateContent?key={api_key}"
    prompt = (
        "You are an expert translator. Translate the following video transcript to natural, clear English. "
        "Translate all non-English (such as Hindi, Arabic, Spanish, etc.) text into English. "
        "Return ONLY the translated English transcript. Do not add any introductory or concluding comments.\n\n"
        f"Transcript:\n{text}"
    )
    payload = {
        "contents": [{"parts": [{"text": prompt}]}]
    }

    try:
        logger.info("Translating transcript to English via Gemini...")
        with httpx.Client(timeout=60.0) as client:
            res = client.post(url, json=payload)
            if res.status_code == 200:
                data = res.json()
                translated = data["candidates"][0]["content"]["parts"][0]["text"].strip()
                if translated:
                    logger.info("Successfully translated transcript to English.")
                    return translated
            else:
                logger.error(f"Gemini translation failed: status {res.status_code}, response: {res.text}")
                if res.status_code == 429:
                    raise ValueError("Daily AI processing limit reached. Please try again later or configure a new Gemini API key.")
    except Exception as e:
        if "limit reached" in str(e):
            raise e
        logger.error(f"Error during transcript translation: {e}", exc_info=True)

    return text

def fetch_youtube_transcript(video_id: str) -> str:
    """
    Attempts to extract the transcript of a YouTube video using a fallback chain:
    1. YouTube Transcript API (prioritizing English, falling back to translation or Gemini translation)
    2. yt-dlp subtitles (preferring English, translating non-English to English)
    3. Auto-generated captions
    4. Whisper transcription (local CPU-based translation of downloaded audio)
    """
    print("[TRANSCRIPT] Processing started", flush=True)
    print(f"[TRANSCRIPT] Video ID: {video_id}", flush=True)
    logger.info(f"Transcript processing started for video ID: {video_id}")

    # Helper function for cleaning VTT format
    def clean_vtt(vtt_text: str) -> str:
        lines = vtt_text.splitlines()
        clean_lines = []
        for line in lines:
            line = line.strip()
            if not line or line.startswith("WEBVTT") or line.startswith("Kind:") or line.startswith("Language:"):
                continue
            if re.match(r'^\d+$', line):
                continue
            if "-->" in line:
                continue
            line = re.sub(r'<[^>]+>', '', line)
            clean_lines.append(line)
        
        deduped = []
        for line in clean_lines:
            if not deduped or deduped[-1] != line:
                deduped.append(line)
        return " ".join(deduped).strip()

    # 1. YouTube Transcript API with English prioritization and Gemini Translation
    try:
        print("[LOG] Checking YouTube Transcript API with English prioritization", flush=True)
        api = YouTubeTranscriptApi()
        transcript_list = api.list(video_id)
        
        # A. Try English (manual or auto-generated)
        try:
            t_obj = transcript_list.find_transcript(['en', 'en-US', 'en-GB'])
            data = t_obj.fetch()
            transcript = " ".join([item.text for item in data]).strip()
            if transcript:
                print(f"[TRANSCRIPT] Transcript source selected: YouTube Transcript API (English, Generated={t_obj.is_generated})", flush=True)
                return transcript
        except Exception:
            pass
            
        # B. Try to find any translatable manual/auto transcript and translate to English via API
        try:
            t_obj = None
            for t in transcript_list:
                if t.is_translatable:
                    t_obj = t
                    break
            if t_obj:
                t_trans = t_obj.translate('en')
                data = t_trans.fetch()
                transcript = " ".join([item.text for item in data]).strip()
                if transcript:
                    print(f"[TRANSCRIPT] Transcript source selected: YouTube Transcript API (Translated {t_obj.language_code} to en via API)", flush=True)
                    return transcript
        except Exception:
            pass
            
        # C. Try first available manual or auto transcript and translate to English via Gemini
        try:
            t_first = next(iter(transcript_list))
            data = t_first.fetch()
            transcript = " ".join([item.text for item in data]).strip()
            if transcript:
                print(f"[TRANSCRIPT] Transcript source selected: YouTube Transcript API ({t_first.language_code}). Translating to English via Gemini...", flush=True)
                return translate_to_english_via_gemini(transcript)
        except ValueError as ve:
            if "limit reached" in str(ve):
                raise ve
            pass
        except Exception as e:
            if "limit reached" in str(e):
                raise e
            pass

    except Exception as e:
        logger.warning(f"YouTube Transcript API prioritized fetch failed: {e}")
        print(f"[LOG] YouTube Transcript API prioritized fetch failed: {e}", flush=True)

    # 2. yt-dlp subtitles (Manual/Official)
    try:
        print("[LOG] Checking yt-dlp subtitles", flush=True)
        url = f"https://www.youtube.com/watch?v={video_id}"
        ydl_opts = {
            'skip_download': True,
            'quiet': True,
            'no_warnings': True,
        }
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            subtitles = info.get('subtitles', {})
            target_lang = None
            is_eng = False
            for lang in ['en', 'en-US', 'en-GB']:
                if lang in subtitles:
                    target_lang = lang
                    is_eng = True
                    break
            if not target_lang and subtitles:
                target_lang = list(subtitles.keys())[0]
            
            if target_lang:
                sub_list = subtitles[target_lang]
                json3_url = next((item['url'] for item in sub_list if item.get('ext') == 'json3'), None)
                transcript = None
                if json3_url:
                    r = httpx.get(json3_url, timeout=10.0)
                    events = r.json().get('events', [])
                    text_parts = []
                    for e in events:
                        if 'segs' in e:
                            text_parts.append(''.join([s.get('utf8', '') for s in e.get('segs', [])]))
                    transcript = " ".join(text_parts).strip()
                    transcript = re.sub(r'\s+', ' ', transcript)
                else:
                    vtt_url = next((item['url'] for item in sub_list if item.get('ext') == 'vtt'), None)
                    if vtt_url:
                        r = httpx.get(vtt_url, timeout=10.0)
                        transcript = clean_vtt(r.text)
                
                if transcript:
                    if is_eng:
                        print("[TRANSCRIPT] Transcript source selected: yt-dlp subtitles (English)", flush=True)
                        return transcript
                    else:
                        print(f"[TRANSCRIPT] Transcript source selected: yt-dlp subtitles ({target_lang}). Translating to English via Gemini...", flush=True)
                        return translate_to_english_via_gemini(transcript)
    except Exception as e:
        if "limit reached" in str(e):
            raise e
        logger.warning(f"yt-dlp subtitles (Manual) failed for video {video_id}: {e}")
        print(f"[LOG] yt-dlp subtitles (Manual) unavailable: {e}", flush=True)

    # 3. Auto-generated captions
    try:
        print("[LOG] Checking Auto-generated captions", flush=True)
        url = f"https://www.youtube.com/watch?v={video_id}"
        ydl_opts = {
            'skip_download': True,
            'quiet': True,
            'no_warnings': True,
        }
        transcript = None
        target_lang = None
        is_eng = False
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            info = ydl.extract_info(url, download=False)
            auto_caps = info.get('automatic_captions', {})
            for lang in ['en', 'en-orig', 'en-US', 'en-GB']:
                if lang in auto_caps:
                    target_lang = lang
                    is_eng = True
                    break
            if not target_lang and auto_caps:
                target_lang = list(auto_caps.keys())[0]
            
            if target_lang:
                sub_list = auto_caps[target_lang]
                json3_url = next((item['url'] for item in sub_list if item.get('ext') == 'json3'), None)
                if json3_url:
                    r = httpx.get(json3_url, timeout=10.0)
                    events = r.json().get('events', [])
                    text_parts = []
                    for e in events:
                        if 'segs' in e:
                            text_parts.append(''.join([s.get('utf8', '') for s in e.get('segs', [])]))
                    transcript = " ".join(text_parts).strip()
                    transcript = re.sub(r'\s+', ' ', transcript)
                
                if not transcript or not transcript.strip():
                    vtt_url = next((item['url'] for item in sub_list if item.get('ext') == 'vtt'), None)
                    if vtt_url:
                        r = httpx.get(vtt_url, timeout=10.0)
                        transcript = clean_vtt(r.text)

        if transcript and transcript.strip():
            if is_eng:
                print("[TRANSCRIPT] Transcript source selected: Auto-generated captions (English)", flush=True)
                return transcript
            else:
                print(f"[TRANSCRIPT] Transcript source selected: Auto-generated captions ({target_lang}). Translating to English via Gemini...", flush=True)
                return translate_to_english_via_gemini(transcript)
    except Exception as e:
        if "limit reached" in str(e):
            raise e
        logger.warning(f"Auto-generated captions failed for video {video_id}: {e}")
        print(f"[LOG] Auto-generated captions unavailable: {e}", flush=True)

    # 4. Whisper transcription (Existing logic, modified to translate audio)
    print("[LOG] Checking Whisper transcription", flush=True)
    temp_dir = os.path.join(BACKEND_DIR, "data")
    os.makedirs(temp_dir, exist_ok=True)
    output_template = os.path.join(temp_dir, f"temp_audio_{video_id}")
    audio_path = f"{output_template}.mp3"
    
    if os.path.exists(audio_path):
        try:
            os.remove(audio_path)
        except Exception:
            pass

    url = f"https://www.youtube.com/watch?v={video_id}"
    logged_started = False
    logged_finished = False

    def progress_hook(d):
        if d.get('status') == 'finished':
            print(f"[LOG] Download completed for video ID={video_id}", flush=True)

    def postprocessor_hook(d):
        nonlocal logged_started, logged_finished
        if d.get('status') == 'started' and d.get('postprocessor') == 'ExtractAudio':
            if not logged_started:
                print(f"[LOG] FFmpeg processing started for video ID={video_id}", flush=True)
                logged_started = True
        elif d.get('status') == 'finished' and d.get('postprocessor') == 'ExtractAudio':
            if not logged_finished:
                print(f"[LOG] FFmpeg processing completed for video ID={video_id}", flush=True)
                logged_finished = True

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
        'progress_hooks': [progress_hook],
        'postprocessor_hooks': [postprocessor_hook]
    }
    
    print(f"[LOG] Download started for video ID={video_id}", flush=True)
    try:
        with yt_dlp.YoutubeDL(ydl_opts) as ydl:
            ydl.download([url])
        if not os.path.exists(audio_path):
            raise ValueError("Audio extraction failed: MP3 file was not generated by yt-dlp.")
            
        print(f"[LOG] Whisper transcription (translation to English) started for video ID={video_id}", flush=True)
        model = whisper.load_model("tiny")
        # Run whisper with task="translate" to translate any non-English audio to English transcript
        result = model.transcribe(audio_path, task="translate")
        transcript = result.get("text", "").strip()
        
        if transcript and transcript.strip():
            print("[TRANSCRIPT] Transcript source selected: Whisper transcription (Translated)", flush=True)
            print("[TRANSCRIPT] Transcript received", flush=True)
            print(f"[TRANSCRIPT] Transcript length: {len(transcript)}", flush=True)
            logger.info(f"Transcript generated and translated via Whisper for video ID {video_id}.")
            return transcript
        else:
            raise ValueError("Whisper transcription text is empty.")
    except Exception as e:
        logger.error(f"Whisper transcription failed for video {video_id}: {e}", exc_info=True)
        print(f"[ERROR] Whisper transcription failed: {e}", flush=True)
        raise ValueError(f"Whisper transcription failed: {str(e)}") from e
    finally:
        if os.path.exists(audio_path):
            try:
                os.remove(audio_path)
            except Exception as cleanup_err:
                print(f"[WARNING] Failed to remove temporary audio file {audio_path}: {cleanup_err}", flush=True)

    raise ValueError("All transcript extraction methods failed.")
