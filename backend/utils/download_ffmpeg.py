import os
import urllib.request
import zipfile
import shutil

ZIP_URL = "https://www.gyan.dev/ffmpeg/builds/ffmpeg-release-essentials.zip"
BACKEND_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BIN_DIR = os.path.join(BACKEND_DIR, "bin")
DATA_DIR = os.path.join(BACKEND_DIR, "data")
ZIP_PATH = os.path.join(DATA_DIR, "ffmpeg.zip")

def download_and_extract_ffmpeg():
    # 1. Create target directories if they don't exist
    os.makedirs(BIN_DIR, exist_ok=True)
    os.makedirs(DATA_DIR, exist_ok=True)

    print(f"Downloading FFmpeg from {ZIP_URL}...")
    print("This is ~100MB and may take a moment...")
    
    # 2. Download ZIP file
    try:
        req = urllib.request.Request(
            ZIP_URL, 
            headers={'User-Agent': 'Mozilla/5.0 (Windows NT 10.0; Win64; x64)'}
        )
        with urllib.request.urlopen(req) as response, open(ZIP_PATH, 'wb') as out_file:
            shutil.copyfileobj(response, out_file)
        print("Download complete.")
    except Exception as e:
        print(f"Error downloading ZIP: {e}")
        return False

    # 3. Extract ffmpeg.exe and ffprobe.exe
    print("Extracting ffmpeg.exe and ffprobe.exe...")
    try:
        extracted_count = 0
        with zipfile.ZipFile(ZIP_PATH, 'r') as zip_ref:
            for member in zip_ref.namelist():
                filename = os.path.basename(member)
                if filename in ("ffmpeg.exe", "ffprobe.exe"):
                    target_path = os.path.join(BIN_DIR, filename)
                    with zip_ref.open(member) as source, open(target_path, 'wb') as target:
                        shutil.copyfileobj(source, target)
                    print(f"Extracted {filename} to {target_path}")
                    extracted_count += 1
        
        if extracted_count == 2:
            print("FFmpeg and FFprobe successfully extracted.")
            success = True
        else:
            print(f"Failed to find both executables in the zip. Extracted: {extracted_count}")
            success = False
    except Exception as e:
        print(f"Error during extraction: {e}")
        success = False
    finally:
        # 4. Clean up zip
        if os.path.exists(ZIP_PATH):
            os.remove(ZIP_PATH)
            print("Cleaned up temporary zip file.")
            
    return success

if __name__ == "__main__":
    download_and_extract_ffmpeg()
