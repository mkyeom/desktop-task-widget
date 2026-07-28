"""tasks.json 단일 데이터 계층 — 이 모듈 외부에서 tasks.json을 직접 만지지 않는다."""
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TASKS_PATH = os.path.join(BASE_DIR, "data", "tasks.json")


def _now_iso():
    return datetime.now(KST).isoformat(timespec="seconds")


def load(path=TASKS_PATH):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def save(data, path=TASKS_PATH):
    data["updated_at"] = _now_iso()
    directory = os.path.dirname(path)
    os.makedirs(directory, exist_ok=True)
    fd, tmp = tempfile.mkstemp(dir=directory, suffix=".tmp")
    try:
        with os.fdopen(fd, "w", encoding="utf-8") as f:
            json.dump(data, f, ensure_ascii=False, indent=2)
        os.replace(tmp, path)
    finally:
        if os.path.exists(tmp):
            os.remove(tmp)


def toggle(task_id, path=TASKS_PATH):
    data = load(path)
    if data is None:
        return None
    for project in data["projects"]:
        for task in project["tasks"]:
            if task["id"] != task_id:
                continue
            if task["status"] == "done":
                task["status"] = task.pop("prev_status", "todo")
                task["done_at"] = None
            else:
                task["prev_status"] = task["status"]
                task["status"] = "done"
                task["done_at"] = _now_iso()
            save(data, path)
            return task
    return None


def _next_seq(tasks, key):
    prefix = key.lower() + "-"
    seqs = [int(t["id"][len(prefix):]) for t in tasks
            if t["id"].startswith(prefix) and t["id"][len(prefix):].isdigit()]
    return max(seqs, default=0) + 1


def merge(new_projects, path=TASKS_PATH):
    """daily에서 뽑은 새 목록을 기존 파일과 제목 기준으로 병합한다.

    - 제목이 일치하면 기존 항목 유지 (id·status·done_at 보존, detail만 갱신)
    - 새 목록에 없는 기존 항목: done이면 제거, 미완료면 유지
    - 새 항목은 연번 id를 발급
    - new_projects에 아예 없는 key(프로젝트)는 기존 그대로 보존 (삭제하지 않음)
    """
    current = load(path) or {"updated_at": _now_iso(), "projects": []}
    current_by_key = {p["key"]: p["tasks"] for p in current["projects"]}

    merged_projects = []
    for new_proj in new_projects:
        key = new_proj["key"]
        existing = current_by_key.get(key, [])
        existing_by_title = {t["title"]: t for t in existing}
        merged, used_titles = [], set()

        for new_task in new_proj["tasks"]:
            title = new_task["title"]
            used_titles.add(title)
            if title in existing_by_title:
                kept = existing_by_title[title]
                kept["detail"] = new_task.get("detail")
                merged.append(kept)
            else:
                merged.append({
                    "id": f"{key.lower()}-{_next_seq(existing + merged, key):03d}",
                    "title": title,
                    "detail": new_task.get("detail"),
                    "status": new_task.get("status", "todo"),
                    "done_at": None,
                })

        for task in existing:  # 새 목록에 없는 기존 항목
            if task["title"] not in used_titles and task["status"] != "done":
                merged.append(task)

        merged_projects.append({"key": key, "tasks": merged})

    new_keys = {p["key"] for p in new_projects}
    for project in current["projects"]:  # new_projects에 아예 없는 프로젝트는 통째로 보존
        if project["key"] not in new_keys:
            merged_projects.append(project)

    result = {"updated_at": _now_iso(), "projects": merged_projects}
    save(result, path)
    return result
