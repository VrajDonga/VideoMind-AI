import os
import sys
import httpx
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.platypus import SimpleDocTemplate, Paragraph, Spacer
from reportlab.lib.styles import getSampleStyleSheet, ParagraphStyle
from reportlab.lib.pagesizes import letter
import html

# Setup directories
backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(backend_dir, "resources", "fonts")
os.makedirs(FONT_DIR, exist_ok=True)

FONTS = {
    "NotoSans-Regular.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Regular.ttf",
    "NotoSans-Bold.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSans/NotoSans-Bold.ttf",
    "NotoSansDevanagari-Regular.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Regular.ttf",
    "NotoSansDevanagari-Bold.ttf": "https://github.com/googlefonts/noto-fonts/raw/main/hinted/ttf/NotoSansDevanagari/NotoSansDevanagari-Bold.ttf"
}

def download_fonts():
    for name, url in FONTS.items():
        path = os.path.join(FONT_DIR, name)
        if not os.path.exists(path):
            print(f"Downloading {name} from {url}...")
            r = httpx.get(url, timeout=30.0, follow_redirects=True)
            if r.status_code == 200:
                with open(path, "wb") as f:
                    f.write(r.content)
                print(f"Successfully downloaded {name}.")
            else:
                raise RuntimeError(f"Failed to download font {name}: status {r.status_code}")
        else:
            print(f"{name} already exists at {path}.")

def format_multilingual_text(text: str, is_bold: bool = False) -> str:
    latin_font = "NotoSans-Bold" if is_bold else "NotoSans"
    hindi_font = "NotoSansDevanagari-Bold" if is_bold else "NotoSansDevanagari"
    
    try:
        font_latin = pdfmetrics.getFont(latin_font)
        font_hindi = pdfmetrics.getFont(hindi_font)
    except Exception:
        return html.escape(text)

    sanitized_chunks = []
    for char in text:
        if char in ('\n', '\r', '\t', ' '):
            sanitized_chunks.append(char)
            continue
            
        char_code = ord(char)
        has_latin = hasattr(font_latin, 'face') and hasattr(font_latin.face, 'charToGlyph') and char_code in font_latin.face.charToGlyph
        has_hindi = hasattr(font_hindi, 'face') and hasattr(font_hindi.face, 'charToGlyph') and char_code in font_hindi.face.charToGlyph
        
        if has_latin:
            sanitized_chunks.append(html.escape(char))
        elif has_hindi:
            sanitized_chunks.append(f'<font name="{hindi_font}">{html.escape(char)}</font>')
        else:
            # Skip unsupported characters (like emojis or special symbols not present in either font)
            continue
            
    return "".join(sanitized_chunks)

def generate_test_pdf():
    download_fonts()
    
    # Register Noto Sans
    pdfmetrics.registerFont(TTFont("NotoSans", os.path.join(FONT_DIR, "NotoSans-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("NotoSans-Bold", os.path.join(FONT_DIR, "NotoSans-Bold.ttf")))
    # Register Noto Sans Devanagari
    pdfmetrics.registerFont(TTFont("NotoSansDevanagari", os.path.join(FONT_DIR, "NotoSansDevanagari-Regular.ttf")))
    pdfmetrics.registerFont(TTFont("NotoSansDevanagari-Bold", os.path.join(FONT_DIR, "NotoSansDevanagari-Bold.ttf")))
    
    buffer_path = os.path.join(backend_dir, "scratch", "test_combined_output.pdf")
    doc = SimpleDocTemplate(buffer_path, pagesize=letter)
    styles = getSampleStyleSheet()
    
    # Custom styles using NotoSans
    title_style = ParagraphStyle(
        'NotoTitle',
        parent=styles['Normal'],
        fontName='NotoSans-Bold',
        fontSize=16,
        leading=20,
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'NotoBody',
        parent=styles['Normal'],
        fontName='NotoSans',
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
    
    story.append(Paragraph(format_multilingual_text("Video Intelligence Report (Unicode Test)", is_bold=True), title_style))
    story.append(Spacer(1, 10))
    
    for text in raw_texts:
        formatted = format_multilingual_text(text, is_bold=False)
        safe_orig = text.encode('ascii', errors='replace').decode('ascii')
        safe_form = formatted.encode('ascii', errors='replace').decode('ascii')
        print(f"Original:  {safe_orig}")
        print(f"Formatted: {safe_form}")
        story.append(Paragraph(formatted, body_style))
        story.append(Spacer(1, 5))
        
    doc.build(story)
    print(f"Test PDF generated at {buffer_path}")

if __name__ == "__main__":
    generate_test_pdf()
