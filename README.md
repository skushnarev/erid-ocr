# ERID OCR

Небольшой локальный сервис для распознавания маркировки рекламы `ERID` на картинках (Telegram web client).
Проект включает:
- OCR-утилиту (`erid_detect.py`) на базе EasyOCR,
- локальный REST API (`erid_api.py`) с файловым кэшем,
- простой tray-менеджер для Windows (`tray.py`) для запуска/остановки сервера,
- небольшой userscript/extension для подсветки постов в веб-телеграме (папка `extension/`).

---

## Требования

- Python >= 3.12
- Poetry (рекомендуется для управления окружением)
- (опционально, но рекомендуется для скорости) CUDA-enabled GPU + подходящая версия PyTorch для вашей видеокарты (пример — CUDA 12.1 для RTX 40xx)

---

## Установка (Windows / PowerShell)

1. Клонируйте репозиторий и перейдите в папку проекта.
2. Рекомендуется использовать in-project виртуальное окружение (в проекте уже настроено `poetry.toml`).

```powershell
# на Windows PowerShell: увеличить таймаут сетевых запросов Poetry (если нужно)
$env:POETRY_REQUESTS_TIMEOUT = "120"

# установить зависимости через Poetry
poetry install

# если хотите GPU-версии PyTorch — установите через pip (примеры для CUDA 12.1)
poetry run pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121

# прогрев, распознать картинку что ты прогрузилась модель  
python .\erid_detect.py .\erid.png gpu
````

> ⚠️ Подберите версию PyTorch/CUDA под вашу систему и драйверы. Некорректная комбинация приведёт к ошибкам при импорте `torch`.

### Альтернатива (bash / Linux / WSL)

```bash
export POETRY_REQUESTS_TIMEOUT=120
poetry install
poetry run pip install torch torchvision torchaudio --index-url https://download.pytorch.org/whl/cu121
```

---

## Быстрый тест (локально)

Проверка работы OCR и модели (перед интеграцией в API):

```bash
# распознать локальную картинку (gpu — опциональный аргумент)
python erid_detect.py ./erid.png gpu
```

Вы получите в консоли JSON:

```json
{
  "erid_f": true,
  "erid": "2SDnjfZ2BNYe",
  "msg": "весь распознанный текст..."
}
```

---

## Запуск REST API

API хранит кэш результатов в `cache/{sha256}.json`.

```bash
# запуск сервера (по умолчанию 127.0.0.1:8000)
python erid_api.py
```

Пример запроса (curl), отправляем картинку на OCR (параметр `gpu=true` — если хотите задействовать GPU):

```bash
curl -X POST "http://127.0.0.1:8000/ocr?gpu=true" -F "file=@./erid.png"
```

Ответ — JSON в том же формате, что и `erid_detect.py`.

---

## Запуск tray-утилиты (Windows)

`tray.py` добавляет иконку в системный трей с меню:

* **Start** — запустить `erid_api.py`
* **Stop** — остановить сервер
* **Exit** — выйти из трея (и остановить сервер, если он запущен)

```bash
python tray.py
```

> Для упаковки в exe можно использовать `pyinstaller --noconsole ...`, либо запускать через `pythonw.exe`.

---

## Browser extension (userscript)

В папке `extension/` лежат:

* `script.js` — userscript, который:

  * сначала проверяет текст/ссылки в сообщении на наличие `erid`,
  * если в тексте не найдено — берёт картинки из сообщения и отправляет их в локальный API, ищет текст `erid`,
  * помечает сообщение `data-erid-checked="1"` и/или добавляет CSS-класс `is-ad-erid` для подсветки.
* `styles.css` — стиль для подсветки рекламы.

Я использую расширение `"User JavaScript and CSS"` в Chrome для запуска файлов из `extension/`.

---

## Кэширование

API автоматически кеширует результат по `sha256` содержимого картинки в папке `cache/`.
Повторный запрос с той же картинкой будет возвращён из кеша, GPU не используется.

---

## Troubleshooting

### CORS

Если браузер жалуется на CORS (например при вызове из `https://web.telegram.org`):

```
Access to fetch at 'http://127.0.0.1:8000/ocr' from origin 'https://web.telegram.org' has been blocked by CORS policy
```

Убедитесь, что в `erid_api.py` подключён `CORSMiddleware`:

```python
from fastapi.middleware.cors import CORSMiddleware

app.add_middleware(
    CORSMiddleware,
    allow_origins=["https://web.telegram.org"],  # или ["*"] для dev
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)
```

### PIL.UnidentifiedImageError

Если сервер логирует:

```
PIL.UnidentifiedImageError: cannot identify image file 'tmp...'
```

Это значит, что на сервер попал невалидный/неподдерживаемый формат (svg, мелкая иконка, пустой blob). Решения:

* Фильтровать в userscript только реальные медиавложения (`.media-inner img[src]` и минимальный размер).
* На сервере ловить `UnidentifiedImageError` и возвращать `erid_f: false` вместо 500 ошибки.

### Таймауты / многократные запросы

* В userscript ставим флаг `data-erid-checked="1"` чтобы не дергать API по кругу.
* При активном скролле можно уменьшить частоту опроса или перейти на `MutationObserver`.

---

## Советы / рекомендации

* Для разработки — используйте Poetry (`poetry install`, `poetry shell`) чтобы окружение было предсказуемым.
* Для продакшена/долгой работы — запускайте `erid_api.py` через `tray.py` и включайте GPU (при наличии и совместимой версии PyTorch).
* Храните `poetry.lock` в репозитории; не храните `uv.lock`, если вы не используете инструмент `uv`.

---

## Структура проекта

```
.
├── erid_api.py
├── erid_detect.py
├── tray.py
├── pyproject.toml
├── poetry.lock
├── poetry.toml
├── cache/
└── extension/
    ├── script.js
    └── styles.css
```

---

## Лицензия

MIT

---

## Контакты

Автор: LEXX — [s_kushnarev@rambler.ru](mailto:s_kushnarev@rambler.ru)