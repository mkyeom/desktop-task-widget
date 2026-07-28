"""바탕화면 할 일 위젯 — frameless pywebview 창."""
import json
import os
import sys
import threading
import time

try:
    import webview
except ImportError:
    print("pywebview가 없습니다. 설치 명령: "
          r"C:\Users\milvus\anaconda3\python.exe -m pip install pywebview")
    sys.exit(1)

import tasks_store

BASE_DIR = os.path.dirname(os.path.abspath(__file__))
CONFIG_PATH = os.path.join(BASE_DIR, "data", "config.json")
DEFAULT_GEOMETRY = {"x": None, "y": None, "width": 380, "height": 580}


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
    def __init__(self):
        self.window = None

    def _get_tasks(self):
        return tasks_store.visible_for_widget(tasks_store.load())

    def get_tasks(self):
        return self._get_tasks()

    def toggle_task(self, task_id):
        tasks_store.toggle(task_id)
        return self._get_tasks()

    def add_task(self, project_key, prefix, title, detail=None):
        tasks_store.add_task(project_key, title, detail, prefix=prefix)
        return self._get_tasks()

    def update_task(self, task_id, prefix, title, detail=None):
        tasks_store.update_task(task_id, prefix, title, detail)
        return self._get_tasks()

    def delete_task(self, task_id):
        data = tasks_store.load() or {"projects": []}
        for project in data.get("projects", []):
            for index, task in enumerate(project.get("tasks", [])):
                if task.get("id") != task_id or task.get("status") != "done":
                    continue
                if tasks_store.delete_task(task_id):
                    return {
                        "ok": True,
                        "project_key": project["key"],
                        "task": task,
                        "index": index,
                        "data": self._get_tasks(),
                    }
        return {"ok": False, "data": self._get_tasks()}

    def restore_task(self, project_key, task, index=None):
        restored = tasks_store.restore_task(project_key, task, index)
        return {"ok": restored, "data": self._get_tasks()}

    def close_window(self):
        if self.window is not None:
            self.window.destroy()
        return True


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
                pass
        time.sleep(2)


def main():
    geometry = load_geometry()
    api = Api()
    window = webview.create_window(
        "Tasks",
        url=os.path.join(BASE_DIR, "ui", "index.html"),
        js_api=api,
        frameless=True,
        easy_drag=True,
        x=geometry["x"], y=geometry["y"],
        width=geometry["width"], height=geometry["height"],
        min_size=(300, 360),
    )
    api.window = window
    window.events.closing += lambda: save_geometry(window)
    threading.Thread(target=watch_tasks_file, args=(window,), daemon=True).start()
    webview.start()


if __name__ == "__main__":
    main()
