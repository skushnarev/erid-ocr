# tray.py
import sys
import os
import subprocess
from pathlib import Path
from PIL import Image, ImageDraw
import pystray
from pystray import MenuItem as Item

# Путь к erid_api.py (из той же папки, где запущен tray.py)
BASE_DIR = Path(__file__).resolve().parent
ERID_API = str(BASE_DIR / "erid_api.py")

# Пути к иконкам (если нет - сгенерируем простые)
ICON_ON = BASE_DIR / "icon_on.png"
ICON_OFF = BASE_DIR / "icon_off.png"

# Процесс сервера
server_proc = None

def make_circle_icon(color, size=(64, 64), filename=None):
    img = Image.new("RGBA", size, (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)
    r = min(size)//2 - 4
    cx, cy = size[0]//2, size[1]//2
    draw.ellipse((cx-r, cy-r, cx+r, cy+r), fill=color)
    if filename:
        img.save(filename)
    return img

# Подготовим иконки (если файлов нет — создадим временные изображения)
if not ICON_ON.exists():
    icon_on_img = make_circle_icon("#36D26B")  # green
else:
    icon_on_img = Image.open(ICON_ON)

if not ICON_OFF.exists():
    icon_off_img = make_circle_icon("#9AA0A6")  # gray
else:
    icon_off_img = Image.open(ICON_OFF)

def is_running():
    global server_proc
    return server_proc is not None and server_proc.poll() is None

def start_server(icon, item=None):
    global server_proc
    if is_running():
        print("Server already running")
        return

    # командная строка для запуска (используем текущий Python интерпретатор)
    cmd = [sys.executable, ERID_API]

    # На Windows можно скрыть консоль сервера
    popen_kwargs = dict(stdout=subprocess.DEVNULL, stderr=subprocess.STDOUT, cwd=str(BASE_DIR))
    if os.name == "nt" and hasattr(subprocess, "CREATE_NO_WINDOW"):
        popen_kwargs["creationflags"] = subprocess.CREATE_NO_WINDOW

    try:
        server_proc = subprocess.Popen(cmd, **popen_kwargs)
        print("Started server, pid=", server_proc.pid)
        # обновляем иконку
        icon.icon = icon_on_img
    except Exception as e:
        print("Failed to start server:", e)
        server_proc = None
        icon.icon = icon_off_img

def stop_server(icon, item=None):
    global server_proc
    if not is_running():
        print("Server not running")
        icon.icon = icon_off_img
        return
    try:
        print("Stopping server pid=", server_proc.pid)
        # сначала корректно
        server_proc.terminate()
        try:
            server_proc.wait(timeout=5)
        except subprocess.TimeoutExpired:
            print("Server did not exit, killing...")
            server_proc.kill()
            server_proc.wait(timeout=5)
    except Exception as e:
        print("Error stopping server:", e)
    finally:
        server_proc = None
        icon.icon = icon_off_img

def exit_app(icon, item=None):
    print("Exiting tray...")
    # Остановим сервер, если запущен
    try:
        stop_server(icon)
    except Exception:
        pass
    icon.stop()

# def toggle_server(icon, item):
#     if is_running():
#         stop_server(icon)
#     else:
#         start_server(icon)

def build_menu():
    return (
        Item("Start", start_server),
        Item("Stop", stop_server),
        # Item("Toggle", toggle_server),
        Item("Exit", exit_app),
    )

def on_clicked(icon, item):
    # noop — pystray требует callback signature
    pass

def main():
    icon = pystray.Icon(
        "erid-ocr-tray",
        icon_off_img,
        "ERID OCR",
        menu=pystray.Menu(*build_menu())
    )

    # Перед запуском можем автоматически стартовать сервер — если нужно, раскомментируй:
    start_server(icon)

    print("Tray started. Right-click the icon for menu.")
    # блокирующий вызов, должен выполняться в main thread
    icon.run()

if __name__ == "__main__":
    main()
