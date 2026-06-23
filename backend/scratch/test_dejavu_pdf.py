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
    "DejaVuSans.ttf": "https://github.com/senotrusov/dejavu-fonts-ttf/raw/master/ttf/DejaVuSans.ttf",
    "DejaVuSans-Bold.ttf": "https://github.com/senotrusov/dejavu-fonts-ttf/raw/master/ttf/DejaVuSans-Bold.ttf"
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

def generate_test_pdf():
    download_fonts()
    
    # Register DejaVu Sans
    pdfmetrics.registerFont(TTFont("DejaVuSans", os.path.join(FONT_DIR, "DejaVuSans.ttf")))
    pdfmetrics.registerFont(TTFont("DejaVuSans-Bold", os.path.join(FONT_DIR, "DejaVuSans-Bold.ttf")))
    
    buffer_path = os.path.join(backend_dir, "scratch", "test_dejavu_output.pdf")
    doc = SimpleDocTemplate(buffer_path, pagesize=letter)
    styles = getSampleStyleSheet()
    
    title_style = ParagraphStyle(
        'DVTitle',
        parent=styles['Normal'],
        fontName='DejaVuSans-Bold',
        fontSize=16,
        leading=20,
        spaceAfter=15
    )
    
    body_style = ParagraphStyle(
        'DVBody',
        parent=styles['Normal'],
        fontName='DejaVuSans',
        fontSize=10,
        leading=14,
        spaceAfter=10
    )
    
    story = []
    story.append(Paragraph("DejaVu Sans Render Test", title_style))
    story.append(Spacer(1, 10))
    story.append(Paragraph("Welcome to VideoMind AI! This is English text rendered with DejaVu Sans.", body_style))
    story.append(Paragraph("Arabic test: المترجم: Zeineb Trabelsi", body_style))
    story.append(Paragraph("Unicode test: «Hello» — “World” … 【Test】", body_style))
    
    doc.build(story)
    print(f"Test PDF generated at {buffer_path}")

if __name__ == "__main__":
    generate_test_pdf()
