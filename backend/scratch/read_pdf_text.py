import os
from pypdf import PdfReader

backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
pdf_path = os.path.join(backend_dir, "scratch", "test_dejavu_combined_output.pdf")

if not os.path.exists(pdf_path):
    print("PDF file does not exist!")
else:
    print(f"Reading PDF: {pdf_path}")
    reader = PdfReader(pdf_path)
    for idx, page in enumerate(reader.pages):
        print(f"\n--- Page {idx+1} ---")
        text = page.extract_text()
        print("Characters and their codes:")
        for char in text[:300]:
            print(f"  {repr(char)}: {ord(char)}")
