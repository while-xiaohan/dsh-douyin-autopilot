import sys

from rapidocr import RapidOCR

ocr = RapidOCR()
for path in sys.argv[1:]:
    out = ocr(path)
    print("=" * 20, path)
    txts = getattr(out, "txts", None)
    if not txts:
        print("(no text)")
        continue
    for t in txts:
        print(t)
