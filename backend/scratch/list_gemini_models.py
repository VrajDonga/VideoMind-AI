import os
import sys
import httpx
from dotenv import load_dotenv

scratch_dir = os.path.dirname(os.path.abspath(__file__))
backend_dir = os.path.dirname(scratch_dir)
load_dotenv(os.path.join(backend_dir, ".env"))

api_key = os.getenv("GEMINI_API_KEY")
print("GEMINI_API_KEY:", api_key)

url_v1 = f"https://generativelanguage.googleapis.com/v1/models?key={api_key}"
url_v1beta = f"https://generativelanguage.googleapis.com/v1beta/models?key={api_key}"

print("Trying v1...")
try:
    res = httpx.get(url_v1)
    print("v1 status:", res.status_code)
    if res.status_code == 200:
        models = [m["name"] for m in res.json().get("models", [])]
        print("v1 models:", models)
except Exception as e:
    print("v1 error:", e)

print("Trying v1beta...")
try:
    res = httpx.get(url_v1beta)
    print("v1beta status:", res.status_code)
    if res.status_code == 200:
        models = [m["name"] for m in res.json().get("models", [])]
        print("v1beta models:", models)
except Exception as e:
    print("v1beta error:", e)
