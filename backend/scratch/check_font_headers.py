import os

font_dir = r"c:\Users\hp\Desktop\VideoMind AI\backend\resources\fonts"
for name in os.listdir(font_dir):
    path = os.path.join(font_dir, name)
    if os.path.isfile(path):
        with open(path, "rb") as f:
            header = f.read(16)
        print(f"File: {name}")
        print(f"  Size: {os.path.getsize(path)} bytes")
        print(f"  Header hex: {header.hex()}")
        print(f"  Header ascii: {repr(header)}")
        print("-" * 50)
