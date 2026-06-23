import os
import sys
import httpx
from dotenv import load_dotenv

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
load_dotenv(os.path.join(backend_dir, ".env"))

api_key = os.getenv("GEMINI_API_KEY")

models_to_try = [
    "gemini-2.5-flash",
    "gemini-2.0-flash",
    "gemini-1.5-flash",
    "gemini-1.5-pro",
    "gemini-pro"
]

prompt = "Hello"
payload = {
    "contents": [{"parts": [{"text": prompt}]}]
}

for model in models_to_try:
    print(f"--- Trying model: {model} ---")
    url = f"https://generativelanguage.googleapis.com/v1/models/{model}:generateContent?key={api_key}"
    try:
        res = httpx.post(url, json=payload, timeout=10.0)
        print("Status:", res.status_code)
        if res.status_code == 200:
            print("SUCCESS response:", res.json())
            break
        else:
            print("ERROR response:", res.text[:200])
    except Exception as e:
        print("Exception:", e)
