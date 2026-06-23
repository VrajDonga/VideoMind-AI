import os
import sys
import httpx

# URLs for Noto Sans Devanagari TTF files
URL_REGULAR = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf"
URL_BOLD = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"

def download_test():
    print("Testing font downloads...")
    for name, url in [("Regular", URL_REGULAR), ("Bold", URL_BOLD)]:
        try:
            print(f"Downloading {name} font from {url}...")
            r = httpx.get(url, timeout=30.0, follow_redirects=True)
            print(f"Status: {r.status_code}, Length: {len(r.content)} bytes")
            if r.status_code == 200:
                print(f"Success! First 20 bytes: {r.content[:20]}")
            else:
                print("Failed to download!")
        except Exception as e:
            print(f"Error downloading {name}: {e}")

if __name__ == "__main__":
    download_test()
