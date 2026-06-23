import os
import sys
import httpx
from dotenv import load_dotenv

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
load_dotenv(os.path.join(backend_dir, ".env"))

def translate_via_gemini(text: str) -> str:
    api_key = os.getenv("GEMINI_API_KEY")
    if not api_key:
        print("Error: GEMINI_API_KEY not found!")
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
        res = httpx.post(url, json=payload, timeout=60.0)
        if res.status_code == 200:
            data = res.json()
            return data["candidates"][0]["content"]["parts"][0]["text"].strip()
        else:
            print("Gemini API Error:", res.text)
            return text
    except Exception as e:
        print("Request exception:", e)
        return text

if __name__ == "__main__":
    # A sample Hindi sentence
    hindi_sample = "हेलो एवरीवन माय नेम इज हिमांशु शर्मा एंड आई वेलकम्स यू ऑन इंडियास ग्रेटेस्ट लर्निंग प्लेटफार्म जीएफजी।"
    safe_orig = hindi_sample.encode('ascii', errors='backslashreplace').decode('ascii')
    print("Original:", safe_orig)
    
    translated = translate_via_gemini(hindi_sample)
    safe_trans = translated.encode('ascii', errors='backslashreplace').decode('ascii')
    print("Translated:", safe_trans)
