#!/usr/bin/env python3
import os
import tempfile
import uvicorn
from fastapi import FastAPI, UploadFile, File
from fastapi.responses import JSONResponse

from erid_detect import ocr_on_image

app = FastAPI(title="ERID OCR API")

@app.post("/ocr")
async def ocr_endpoint(file: UploadFile = File(...), gpu: bool = False):
    # создаём временный файл в системном temp-каталоге
    with tempfile.NamedTemporaryFile(delete=False, suffix=os.path.splitext(file.filename)[1]) as tmp:
        tmp.write(await file.read())
        tmp_path = tmp.name

    try:
        result = ocr_on_image(tmp_path, use_gpu=gpu)
    finally:
        if os.path.exists(tmp_path):
            os.remove(tmp_path)

    return JSONResponse(content=result)
if __name__ == "__main__":
    # запуск: python erid_api.py
    uvicorn.run("erid_api:app", host="127.0.0.1", port=8000, reload=False)
