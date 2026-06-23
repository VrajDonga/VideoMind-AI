import os
import sys

# Add backend directory to path
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if backend_dir not in sys.path:
    sys.path.insert(0, backend_dir)

from services.youtube_service import extract_video_id

def test_extract_video_id():
    urls = [
        "https://www.youtube.com/watch?v=03EEJjfkfhA",
        "https://youtu.be/03EEJjfkfhA",
        "https://www.youtube.com/live/03EEJjfkfhA",
        "https://www.youtube.com/watch?v=03EEJjfkfhA&feature=shared",
        "https://www.youtube.com/shorts/03EEJjfkfhA",
        "https://youtube.com/live/03EEJjfkfhA?si=xyz",
        "03EEJjfkfhA"
    ]
    
    expected_id = "03EEJjfkfhA"
    
    print("Verifying YouTube URL extraction patterns:")
    for url in urls:
        extracted = extract_video_id(url)
        print(f"  Input: {url} -> Extracted: {extracted}")
        assert extracted == expected_id, f"Extraction failed for: {url} (expected {expected_id}, got {extracted})"
        
    print("\nALL YOUTUBE LIVE & NORMALIZATION VERIFICATIONS PASSED SUCCESSFULLY!")

if __name__ == "__main__":
    test_extract_video_id()
