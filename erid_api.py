#!/usr/bin/env python3
import os
import tempfile
import hashlib
import json
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from erid_detect import ocr_on_image

CACHE_DIR = "cache"
os.makedirs(CACHE_DIR, exist_ok=True)

app = FastAPI(title="ERID OCR API")

# --- Разрешаем CORS ---
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],  # можно ограничить ['https://web.telegram.org']
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

def sha256sum(data: bytes) -> str:
    h = hashlib.sha256()
    h.update(data)
    return h.hexdigest()

@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...), gpu: bool = False):
    # читаем данные файла
    content = await file.read()
    file_hash = sha256sum(content)
    cache_path = os.path.join(CACHE_DIR, f"{file_hash}.json")

    # проверяем кэш
    if os.path.exists(cache_path):
        with open(cache_path, "r", encoding="utf-8") as f:
            cached_result = json.load(f)
        return JSONResponse(content=cached_result)

    # если нет в кэше → сохраняем во временный файл
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
        tmp.write(content)
        tmp_path = tmp.name

    try:
        result = ocr_on_image(tmp_path, use_gpu=gpu)
        # сохраняем в кэш
        with open(cache_path, "w", encoding="utf-8") as f:
            json.dump(result, f, ensure_ascii=False)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return JSONResponse(content=result)

if __name__ == "__main__":
    # запуск: python erid_api.py
    uvicorn.run("erid_api:app", host="127.0.0.1", port=8000, reload=False)
