#!/usr/bin/env python3
import sys
import os
import json
import re
from PIL import Image
import numpy as np

def install_instructions():
    print("EasyOCR not found. Please install dependencies:")
    print("  poetry add easyocr opencv-python-headless pillow")
    print("If you want GPU support, also install a CUDA-compatible torch, e.g.:")
    print("  poetry run pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121")
    sys.exit(2)

try:
    import easyocr
except Exception:
    install_instructions()

try:
    import cv2
except Exception:
    print("opencv-python-headless (cv2) is required. poetry add opencv-python-headless")
    sys.exit(2)

# optional fuzzy lib
try:
    import Levenshtein
    have_lev = True
except Exception:
    have_lev = False

def preprocess_for_ocr(pil_img):
    """
    Return list of preprocessed images (numpy arrays in RGB) to try with OCR.
    We produce a few variants (resized, thresholded, contrast-stretched).
    """
    arr = np.array(pil_img.convert('RGB'))
    imgs = []

    # Resize up if image is small (helps OCR)
    h, w = arr.shape[:2]
    if max(h, w) < 800:
        scale = 800.0 / max(h, w)
        arr = cv2.resize(arr, None, fx=scale, fy=scale, interpolation=cv2.INTER_CUBIC)
    imgs.append(arr.copy())

    # grayscale + median blur + adaptive threshold
    gray = cv2.cvtColor(arr, cv2.COLOR_RGB2GRAY)
    blur = cv2.medianBlur(gray, 3)
    try:
        th = cv2.adaptiveThreshold(blur, 255, cv2.ADAPTIVE_THRESH_GAUSSIAN_C,
                                   cv2.THRESH_BINARY, 11, 2)
        imgs.append(cv2.cvtColor(th, cv2.COLOR_GRAY2RGB))
    except Exception:
        pass

    # simple contrast normalization/stretch
    try:
        stret = cv2.normalize(gray, None, 0, 255, cv2.NORM_MINMAX)
        imgs.append(cv2.cvtColor(stret, cv2.COLOR_GRAY2RGB))
    except Exception:
        pass

    return imgs

def normalize_text(s):
    """
    Normalize text to help matching: lowercase, replace common cyrillic->latin confusables,
    remove non-alnum except colon.
    """
    s = s.lower()
    # replace similar-looking cyrillic letters with latin where useful
    s = s.replace('е', 'e')  # cyrillic e -> latin e
    s = s.replace('і', 'i')
    s = s.replace('о', 'o')
    s = re.sub(r'[^a-z0-9:]', '', s)
    return s

def extract_erid_from_texts(texts):
    """
    Try several strategies to find ERID:
    1) regex like ERID[: -]CODE
    2) direct occurrence of 'erid' and following contiguous token
    3) fuzzy match to 'erid' (if Levenshtein available)
    Returns (found_bool, code_or_None)
    """
    joined = " ".join(texts)

    # 1) explicit pattern: ERID: <code>
    pat = re.compile(r'erid[:\-\s]*([a-z0-9\-_]{4,80})', flags=re.I)
    m = pat.search(joined)
    if m:
        return True, m.group(1)

    # 2) direct substring with normalization
    norm = normalize_text(joined)
    if 'erid' in norm:
        idx = norm.find('erid')
        tail = norm[idx+4: idx+4+80]  # look after erid
        # strip separators
        tail = tail.lstrip(':').lstrip('-').lstrip('_')
        m2 = re.match(r'([a-z0-9\-_]{4,80})', tail)
        if m2:
            return True, m2.group(1)
        return True, None

    # 3) fuzzy: allow one edit distance (e.g., е->e confusion) and attempt to capture adjacent token
    if have_lev:
        target = 'erid'
        for t in texts:
            s = re.sub(r'[^a-z0-9]', '', t.lower())
            for i in range(max(0, len(s) - len(target) - 3)):
                sub = s[i:i + len(target)]
                if sub and Levenshtein.distance(sub, target) <= 1:
                    tail = s[i + len(target): i + len(target) + 80]
                    m3 = re.match(r'([a-z0-9\-_]{4,80})', tail)
                    if m3:
                        return True, m3.group(1)
                    return True, None

    return False, None

def ocr_on_image(path, use_gpu=False):
    """
    Run EasyOCR on an image path, trying a few preprocessing variants and rotations.
    Returns dict: { erid_f: bool, erid: code or None, msg: concatenated OCR text }
    """
    if not os.path.exists(path):
        return {'error': 'file not found', 'path': path}

    pil = Image.open(path).convert('RGB')

    # init reader. Оставил en, так лучше ищет erid на сложных шрифтах ['ru', 'en']
    reader = easyocr.Reader(['en'], gpu=use_gpu)

    all_texts = []
    # Повороты пока отключил для ускорения
    # rotated = [0, -90, 90, 180]
    rotated = [0,]
    for angle in rotated:
        pil_r = pil.rotate(angle, expand=True) if angle != 0 else pil
        imgs = preprocess_for_ocr(pil_r)
        for img in imgs:
            try:
                # detail=0 returns list of strings
                res = reader.readtext(img, detail=0)
            except Exception:
                res = []
            if res:
                all_texts.extend(res)

    # dedupe/cleanup short junk
    all_texts = [t.strip() for t in all_texts if t and len(t.strip()) >= 2]

    erid_f, code = extract_erid_from_texts(all_texts)
    return {
        'erid_f': bool(erid_f),
        'erid': code if code else None,
        'msg': " ".join(all_texts)
    }

if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Usage: python erid_detect.py /path/to/image.png")
        print("No path provided - exiting.")
        sys.exit(1)

    path = sys.argv[1]
    # optional second arg: 'gpu' to enable GPU (if EasyOCR/PyTorch + CUDA installed)
    use_gpu = False
    if len(sys.argv) >= 3 and sys.argv[2].lower() in ('1', 'true', 'gpu'):
        use_gpu = True

    out = ocr_on_image(path, use_gpu=use_gpu)
    # print JSON to console
    print(json.dumps(out, ensure_ascii=False))
