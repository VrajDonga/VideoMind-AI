import os
from pypdf import PdfReader

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pdf_path = os.path.join(backend_dir, "scratch", "video_f9310d98-8e4f-4a17-9c36-3d155598292a.pdf")

if not os.path.exists(pdf_path):
    print("TCS PDF file does not exist!")
else:
    print(f"Reading TCS PDF: {pdf_path}")
    reader = PdfReader(pdf_path)
    for idx, page in enumerate(reader.pages):
        print(f"\n--- Page {idx+1} ---")
        text = page.extract_text()
        
        # Check if the text has blocks or if it can be printed
        # On Windows console, we escape non-ascii, but let's count characters
        non_ascii_count = sum(1 for c in text if ord(c) > 127)
        question_marks = text.count('?')
        print(f"Length of text: {len(text)}")
        print(f"Non-ascii chars count: {non_ascii_count}")
        print(f"Question marks count: {question_marks}")
        
        # Print a raw slice of text
        print("First 500 characters raw:")
        print(repr(text[:500]))
