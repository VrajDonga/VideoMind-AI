import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from services.youtube_service import fetch_youtube_transcript

# Use a short YouTube video ID for testing
video_id = "1a5nyrMtRsk"

print(f"Testing fetch_youtube_transcript with video_id: {video_id}")
try:
    transcript = fetch_youtube_transcript(video_id)
    print("Success! Transcript length:", len(transcript))
    print("Transcript preview:", transcript[:200])
except Exception as e:
    print("ERROR occurred:")
    import traceback
    traceback.print_exc()
