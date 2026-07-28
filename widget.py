"""바탕화면 할일 위젯 — frameless pywebview 창."""
import json
import os
import sys
import threading
import time

try:
    import webview
except ImportError:
    print("pywebview가 없습니다. 설치: "
          r"C:\Users\milvus\anaconda3\python.exe -m pip install pywebview")
    sys.exit(1)

import tasks_store

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "data", "config.json")
DEFAULT_GEOMETRY = {"x": None, "y": None, "width": 360, "height": 540}


def load_geometry():
    try:
        with open(CONFIG_PATH, encoding="utf-8") as f:
            saved = json.load(f)
        if not isinstance(saved, dict):
            return dict(DEFAULT_GEOMETRY)
        return {**DEFAULT_GEOMETRY, **saved}
    except (FileNotFoundError, json.JSONDecodeError):
        return dict(DEFAULT_GEOMETRY)


def save_geometry(window):
    geometry = {"x": window.x, "y": window.y,
                "width": window.width, "height": window.height}
    os.makedirs(os.path.dirname(CONFIG_PATH), exist_ok=True)
    with open(CONFIG_PATH, "w", encoding="utf-8") as f:
        json.dump(geometry, f, ensure_ascii=False, indent=2)


class Api:
    def get_tasks(self):
        return tasks_store.load()

    def toggle_task(self, task_id):
        tasks_store.toggle(task_id)
        return tasks_store.load()


def watch_tasks_file(window):
    last_mtime = None
    while True:
        try:
            mtime = os.path.getmtime(tasks_store.TASKS_PATH)
        except OSError:
            mtime = None
        if mtime != last_mtime:
            last_mtime = mtime
            try:
                window.evaluate_js("refresh()")
            except Exception:
                pass  # 창 종료 직후 경합은 무시
        time.sleep(2)


def main():
    geometry = load_geometry()
    window = webview.create_window(
        "Tasks",
        url=os.path.join(BASE_DIR, "ui", "index.html"),
        js_api=Api(),
        frameless=True,
        easy_drag=True,
        x=geometry["x"], y=geometry["y"],
        width=geometry["width"], height=geometry["height"],
        min_size=(260, 300),
    )
    window.events.closing += lambda: save_geometry(window)
    threading.Thread(target=watch_tasks_file, args=(window,), daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
