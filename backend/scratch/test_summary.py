import os
import sys

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
sys.path.insert(0, backend_dir)

from dotenv import load_dotenv
load_dotenv(os.path.join(backend_dir, ".env"))

from services.summary_service import generate_video_summary

mock_transcript = (
    "Hello everyone. Today we are talking about autonomous AI agents. "
    "In the first section, we will cover the basic architecture, including memory systems and planning loops. "
    "Memory systems let agents store past experiences so they can recall them later. "
    "Planning loops let agents break down complex tasks into smaller sub-tasks. "
    "In the second section, we show a demo of our agent solving a real-world coding problem. "
    "The agent successfully ran code in a sandbox, handled errors, and corrected its own code. "
    "In conclusion, we think autonomous agents will change how we build software. "
    "Thank you for watching."
)

print("Starting summary generation...")
print("GEMINI_API_KEY present:", bool(os.getenv("GEMINI_API_KEY")))
try:
    summary = generate_video_summary(mock_transcript)
    print("SUCCESS! Keys in generated summary:", list(summary.keys()))
    print("Quick Summary points count:", len(summary.get("quick", [])))
    print("Detailed Summary sections count:", len(summary.get("detailed", [])))
    print("Executive Summary preview:\n", summary.get("executive")[:200])
except Exception as e:
    print("ERROR:")
    import traceback
    traceback.print_exc()
