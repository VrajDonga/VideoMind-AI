import os
import sys
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FONT_DIR = os.path.join(backend_dir, "resources", "fonts")

reg_path = os.path.join(FONT_DIR, "NotoSans-Regular.ttf")
dev_reg_path = os.path.join(FONT_DIR, "NotoSansDevanagari-Regular.ttf")

def check_glyphs():
    for name, path in [("NotoSans", reg_path), ("NotoSansDevanagari", dev_reg_path)]:
        if not os.path.exists(path):
            print(f"Error: {path} does not exist!")
            continue
            
        font = TTFont(name, path)
        print(f"\nFont: {name} (File: {path})")
        print(f"  charToGlyph count: {len(font.face.charToGlyph)}")
        
        # Check support for standard characters
        sample_chars = ['A', 'a', 'z', '1', ' ', '?', 'क', 'ा']
        for c in sample_chars:
            supported = ord(c) in font.face.charToGlyph
            glyph_idx = font.face.charToGlyph.get(ord(c)) if supported else None
            print(f"  Supports '{c}' (ord={ord(c)}): {supported} (Glyph index: {glyph_idx})")

if __name__ == "__main__":
    check_glyphs()
