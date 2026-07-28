"""tasks.json 단일 데이터 계층 — 모든 모듈은 이 모듈을 통해서만 접근한다."""
import copy
import json
import os
import tempfile
from datetime import datetime, timedelta, timezone

KST = timezone(timedelta(hours=9))
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
TASKS_PATH = os.path.join(BASE_DIR, "data", "tasks.json")


def _now_iso():
    return datetime.now(KST).isoformat(timespec="seconds")


def _clean_prefix(prefix):
    return str(prefix or "").strip().strip("_")


def _compose_title(prefix, title):
    prefix = _clean_prefix(prefix)
    title = str(title or "").strip()
    if not prefix:
        return title
    marker = prefix + "_"
    if title.casefold().startswith(marker.casefold()):
        return title
    return f"{prefix}_{title.lstrip('_')}"


def load(path=TASKS_PATH):
    try:
        with open(path, encoding="utf-8-sig") as f:
            return json.load(f)
    except (FileNotFoundError, json.JSONDecodeError):
        return None


def visible_for_widget(data, now=None):
    """완료 후 24시간이 지난 작업을 화면용 복사본에서 숨긴다."""
    if data is None:
        return None
    now = now or datetime.now(KST)
    cutoff = now - timedelta(days=1)
    visible = copy.deepcopy(data)

    for project in visible.get("projects", []):
        recent_tasks = []
        for task in project.get("tasks", []):
            if task.get("status") != "done":
                recent_tasks.append(task)
                continue
            done_at = task.get("done_at")
            try:
                completed_at = datetime.fromisoformat(done_at) if done_at else None
                if completed_at and completed_at.tzinfo is None:
                    completed_at = completed_at.replace(tzinfo=KST)
            except (TypeError, ValueError):
                completed_at = None
            if completed_at is None or completed_at > cutoff:
                recent_tasks.append(task)
        project["tasks"] = recent_tasks
    return visible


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


def add_task(project_key, title, detail=None, path=TASKS_PATH, prefix=None):
    """프로젝트에 새 작업을 추가하고 추가된 작업을 반환한다."""
    project_key = str(project_key or "").strip()
    bare_title = str(title or "").strip()
    prefix = _clean_prefix(prefix)
    detail = str(detail or "").strip() or None
    if not project_key or not bare_title:
        raise ValueError("프로젝트와 작업 제목은 필수입니다.")

    data = load(path) or {"updated_at": _now_iso(), "projects": []}
    projects = data.setdefault("projects", [])
    project = next(
        (item for item in projects
         if str(item.get("key", "")).casefold() == project_key.casefold()),
        None,
    )
    if project is None:
        project = {"key": project_key, "tasks": []}
        projects.append(project)

    tasks = project.setdefault("tasks", [])
    task = {
        "id": f"{project['key'].lower()}-{_next_seq(tasks, project['key']):03d}",
        "prefix": prefix or None,
        "title": _compose_title(prefix, bare_title),
        "detail": detail,
        "status": "todo",
        "done_at": None,
    }
    tasks.append(task)
    save(data, path)
    return task


def update_task(task_id, prefix, title, detail=None, path=TASKS_PATH):
    """작업의 prefix, 제목, 상세 내용을 수정한다."""
    prefix = _clean_prefix(prefix)
    bare_title = str(title or "").strip()
    detail = str(detail or "").strip() or None
    if not bare_title:
        raise ValueError("작업 제목은 필수입니다.")

    data = load(path)
    if data is None:
        return None
    for project in data.get("projects", []):
        for task in project.get("tasks", []):
            if task.get("id") != task_id:
                continue
            task["prefix"] = prefix or None
            task["title"] = _compose_title(prefix, bare_title)
            task["detail"] = detail
            save(data, path)
            return task
    return None


def delete_task(task_id, path=TASKS_PATH):
    """완료된 작업만 삭제한다. 삭제 여부를 bool로 반환한다."""
    data = load(path)
    if data is None:
        return False

    for project in data.get("projects", []):
        for index, task in enumerate(project.get("tasks", [])):
            if task.get("id") != task_id:
                continue
            if task.get("status") != "done":
                return False
            del project["tasks"][index]
            save(data, path)
            return True
    return False


def restore_task(project_key, task, index=None, path=TASKS_PATH):
    """삭제 직후 작업을 원래 프로젝트에 복원한다."""
    if not isinstance(task, dict) or not task.get("id") or not task.get("title"):
        raise ValueError("복원할 작업 데이터가 올바르지 않습니다.")

    data = load(path)
    if data is None:
        return False
    project = next(
        (item for item in data.get("projects", []) if item.get("key") == project_key),
        None,
    )
    if project is None:
        return False
    tasks = project.setdefault("tasks", [])
    if any(item.get("id") == task["id"] for item in tasks):
        return False

    position = len(tasks) if index is None else max(0, min(int(index), len(tasks)))
    tasks.insert(position, task)
    save(data, path)
    return True


def _next_seq(tasks, key):
    prefix = key.lower() + "-"
    seqs = [int(t["id"][len(prefix):]) for t in tasks
            if t["id"].startswith(prefix) and t["id"][len(prefix):].isdigit()]
    return max(seqs, default=0) + 1


def merge(new_projects, path=TASKS_PATH):
    """외부에서 추출한 목록을 기존 파일과 작업 제목 기준으로 병합한다.

    - 제목이 같으면 기존 id/status/done_at을 보존하고 detail/prefix만 갱신
    - 새 목록에 없는 기존 작업은 미완료일 때만 유지
    - 새 작업에는 프로젝트별 일련번호 id 발급
    - 입력에 없는 프로젝트는 통째로 유지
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
                if "prefix" in new_task:
                    kept["prefix"] = _clean_prefix(new_task.get("prefix")) or None
                merged.append(kept)
            else:
                merged.append({
                    "id": f"{key.lower()}-{_next_seq(existing + merged, key):03d}",
                    "prefix": _clean_prefix(new_task.get("prefix")) or None,
                    "title": title,
                    "detail": new_task.get("detail"),
                    "status": new_task.get("status", "todo"),
                    "done_at": None,
                })

        for task in existing:
            if task["title"] not in used_titles and task["status"] != "done":
                merged.append(task)

        merged_projects.append({"key": key, "tasks": merged})

    new_keys = {p["key"] for p in new_projects}
    for project in current["projects"]:
        if project["key"] not in new_keys:
            merged_projects.append(project)

    result = {"updated_at": _now_iso(), "projects": merged_projects}
    save(result, path)
    return result
