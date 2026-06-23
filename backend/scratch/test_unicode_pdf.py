import os
import sys
import httpx
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter
import json

# Setup directories
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(backend_dir, "resources", "fonts")
os.makedirs(FONT_DIR, exist_ok=True)

REGULAR_PATH = os.path.join(FONT_DIR, "NotoSansDevanagari-Regular.ttf")
BOLD_PATH = os.path.join(FONT_DIR, "NotoSansDevanagari-Bold.ttf")

URL_REGULAR = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf"
URL_BOLD = "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"

def download_fonts():
    for name, path, url in [("Regular", REGULAR_PATH, URL_REGULAR), ("Bold", BOLD_PATH, URL_BOLD)]:
        if not os.path.exists(path):
            print(f"Downloading {name} font to {path}...")
            r = httpx.get(url, timeout=30.0, follow_redirects=True)
            if r.status_code == 200:
                with open(path, "wb") as f:
                    f.write(r.content)
                print(f"Successfully downloaded {name} font.")
            else:
                raise RuntimeError(f"Failed to download font: status {r.status_code}")
        else:
            print(f"{name} font already exists at {path}.")

def sanitize_text_for_font(text: str, font_name: str) -> str:
    try:
        font = pdfmetrics.getFont(font_name)
    except Exception:
        return text

    if not hasattr(font, 'face') or not hasattr(font.face, 'charToGlyph'):
        return text

    sanitized = []
    for char in text:
        if char in ('\n', '\r', '\t', ' '):
            sanitized.append(char)
            continue
        char_code = ord(char)
        if char_code in font.face.charToGlyph:
            sanitized.append(char)
        else:
            # Replace unsupported characters with empty string (or space) to avoid tofu boxes
            # Emojis are outside standard planes, so we filter them out safely
            sanitized.append('')
    return "".join(sanitized)

def generate_test_pdf():
    download_fonts()
    
    # Register Noto Sans Devanagari fonts
    pdfmetrics.registerFont(TTFont("NotoSansDevanagari", REGULAR_PATH))
    pdfmetrics.registerFont(TTFont("NotoSansDevanagari-Bold", BOLD_PATH))
    
    # Verify fonts registered
    font_reg = pdfmetrics.getFont("NotoSansDevanagari")
    print("NotoSansDevanagari charToGlyph count:", len(font_reg.face.charToGlyph))
    
    buffer_path = os.path.join(backend_dir, "scratch", "test_output.pdf")
    doc = SimpleDocTemplate(buffer_path, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles using NotoSansDevanagari
    title_style = ParagraphStyle(
        'NotoTitle',
        parent=styles['Normal'],
        fontName='NotoSansDevanagari-Bold',
        fontSize=16,
        leading=20,
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'NotoBody',
        parent=styles['Normal'],
        fontName='NotoSansDevanagari',
        fontSize=10,
        leading=14,
        spaceAfter=10
    )
    
    story = []
    
    # Test text containing English, Hindi, Hinglish, emojis, and unicode punctuation
    raw_texts = [
        "Welcome to VideoMind AI Report! 🎥✨",
        "यह एक परीक्षण रिपोर्ट है (This is a test report in Hindi).",
        "Hinglish text: Sab kuch sahi chal raha hai! Kya aapko ye pasand aaya? 👍🏽",
        "Special Unicode Punctuation: «Hello» — “World” … 【Test】",
        "Unrenderable Emoji test: 🌭 🍕 🍔 (should be safely removed without blocks/tofu)"
    ]
    
    story.append(Paragraph(sanitize_text_for_font("Video Intelligence Report (Unicode Test)", "NotoSansDevanagari-Bold"), title_style))
    story.append(Spacer(1, 10))
    
    for text in raw_texts:
        sanitized = sanitize_text_for_font(text, "NotoSansDevanagari")
        safe_orig = text.encode('ascii', errors='replace').decode('ascii')
        safe_san = sanitized.encode('ascii', errors='replace').decode('ascii')
        print(f"Original:  {safe_orig}")
        print(f"Sanitized: {safe_san}")
        story.append(Paragraph(sanitized, body_style))
        story.append(Spacer(1, 5))
        
    doc.build(story)
    print(f"Test PDF generated at {buffer_path}")

if __name__ == "__main__":
    generate_test_pdf()
