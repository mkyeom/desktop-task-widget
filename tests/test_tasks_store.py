import os
import sys
from datetime import datetime, timedelta

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import tasks_store


def make_data():
    return {
        "updated_at": "2026-07-28T09:00:00+09:00",
        "projects": [
            {
                "key": "BMW",
                "tasks": [
                    {"id": "bmw-001", "title": "히트맵 수령", "detail": None,
                     "status": "waiting", "done_at": None},
                    {"id": "bmw-002", "title": "쿼리 전환", "detail": "8월 마감 전",
                     "status": "todo", "done_at": None},
                ],
            },
            {
                "key": "Adapt",
                "tasks": [
                    {"id": "adapt-001", "title": "Meta 점검", "detail": None,
                     "status": "done", "done_at": "2026-07-28T09:30:00+09:00"},
                ],
            },
        ],
    }


def test_load_missing_returns_none(tmp_path):
    assert tasks_store.load(str(tmp_path / "none.json")) is None


def test_load_corrupted_returns_none(tmp_path):
    p = tmp_path / "bad.json"
    p.write_text("{not json", encoding="utf-8")
    assert tasks_store.load(str(p)) is None


def test_save_load_roundtrip_updates_timestamp(tmp_path):
    p = str(tmp_path / "tasks.json")
    data = make_data()
    tasks_store.save(data, p)
    loaded = tasks_store.load(p)
    assert loaded["projects"] == data["projects"]
    assert loaded["updated_at"] != "2026-07-28T09:00:00+09:00"
    assert loaded["updated_at"].endswith("+09:00")


def test_visible_for_widget_hides_completed_after_one_day():
    now = datetime.fromisoformat("2026-07-28T21:00:00+09:00")
    data = make_data()
    data["projects"][1]["tasks"].extend([
        {
            "id": "adapt-002", "title": "최근 완료", "detail": None,
            "status": "done", "done_at": (now - timedelta(hours=23)).isoformat(),
        },
        {
            "id": "adapt-003", "title": "오래된 완료", "detail": None,
            "status": "done", "done_at": (now - timedelta(hours=25)).isoformat(),
        },
    ])

    visible = tasks_store.visible_for_widget(data, now=now)
    adapt_ids = [task["id"] for task in visible["projects"][1]["tasks"]]

    assert "adapt-002" in adapt_ids
    assert "adapt-003" not in adapt_ids
    assert len(data["projects"][1]["tasks"]) == 3


def test_visible_for_widget_keeps_active_and_unparseable_completion():
    data = make_data()
    data["projects"][1]["tasks"][0]["done_at"] = "invalid"

    visible = tasks_store.visible_for_widget(data)

    assert visible["projects"][0]["tasks"] == data["projects"][0]["tasks"]
    assert visible["projects"][1]["tasks"][0]["id"] == "adapt-001"


def test_toggle_marks_done_and_back(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    task = tasks_store.toggle("bmw-001", p)
    assert task["status"] == "done"
    assert task["done_at"] is not None

    task = tasks_store.toggle("bmw-001", p)
    assert task["status"] == "waiting"
    assert task["done_at"] is None
    assert tasks_store.toggle("no-such-id", p) is None


def test_add_task_to_existing_and_new_project(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    added = tasks_store.add_task(
        "BMW", "새 작업", "상세 내용", p, prefix="Funnel Report"
    )
    assert added["id"] == "bmw-003"
    assert added["prefix"] == "Funnel Report"
    assert added["title"] == "Funnel Report_새 작업"
    assert added["status"] == "todo"
    assert added["detail"] == "상세 내용"

    added = tasks_store.add_task("Personal", "개인 작업", path=p)
    assert added["id"] == "personal-001"
    data = tasks_store.load(p)
    assert [project["key"] for project in data["projects"]] == [
        "BMW", "Adapt", "Personal"
    ]


def test_add_task_requires_project_and_title(tmp_path):
    p = str(tmp_path / "tasks.json")
    with pytest.raises(ValueError):
        tasks_store.add_task("", "제목", path=p)
    with pytest.raises(ValueError):
        tasks_store.add_task("BMW", " ", path=p, prefix="Funnel Report")


def test_update_task_changes_prefix_title_and_detail(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    updated = tasks_store.update_task(
        "bmw-001", "Funnel Report", "주간 KPI 검증", "PDF까지 확인", p
    )
    assert updated["prefix"] == "Funnel Report"
    assert updated["title"] == "Funnel Report_주간 KPI 검증"
    assert updated["detail"] == "PDF까지 확인"
    assert updated["status"] == "waiting"
    assert tasks_store.update_task("missing", "A", "B", path=p) is None
def test_delete_only_completed_task(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    assert tasks_store.delete_task("bmw-001", p) is False
    assert tasks_store.delete_task("adapt-001", p) is True
    assert tasks_store.delete_task("no-such-id", p) is False

    data = tasks_store.load(p)
    adapt = next(project for project in data["projects"]
                 if project["key"] == "Adapt")
    assert adapt["tasks"] == []


def test_restore_deleted_task_at_original_position(tmp_path):
    p = str(tmp_path / "tasks.json")
    data = make_data()
    data["projects"][0]["tasks"][0]["status"] = "done"
    tasks_store.save(data, p)

    deleted = data["projects"][0]["tasks"][0].copy()
    assert tasks_store.delete_task("bmw-001", p) is True
    assert tasks_store.restore_task("BMW", deleted, 0, p) is True

    restored = tasks_store.load(p)["projects"][0]["tasks"]
    assert [task["id"] for task in restored] == ["bmw-001", "bmw-002"]
    assert tasks_store.restore_task("BMW", deleted, 0, p) is False


def test_restore_rejects_invalid_or_missing_project(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    with pytest.raises(ValueError):
        tasks_store.restore_task("BMW", {"id": "broken"}, path=p)
    assert tasks_store.restore_task(
        "Missing", {"id": "x-001", "title": "복원"}, path=p
    ) is False


def test_merge_preserves_existing_and_adds_new(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    result = tasks_store.merge([
        {"key": "BMW", "tasks": [
            {"title": "히트맵 수령", "detail": "레이아웃 반영", "status": "todo"},
            {"title": "새 작업", "detail": None, "status": "todo"},
        ]},
        {"key": "Adapt", "tasks": []},
    ], p)

    bmw = next(project for project in result["projects"] if project["key"] == "BMW")
    by_title = {task["title"]: task for task in bmw["tasks"]}
    assert by_title["히트맵 수령"]["id"] == "bmw-001"
    assert by_title["히트맵 수령"]["status"] == "waiting"
    assert "쿼리 전환" in by_title
    assert by_title["새 작업"]["id"] == "bmw-003"

    adapt = next(project for project in result["projects"]
                 if project["key"] == "Adapt")
    assert adapt["tasks"] == []


def test_merge_keeps_projects_missing_from_input(tmp_path):
    p = str(tmp_path / "tasks.json")
    data = make_data()
    data["projects"][1]["tasks"].append(
        {"id": "adapt-002", "title": "미결 작업", "detail": None,
         "status": "todo", "done_at": None}
    )
    tasks_store.save(data, p)

    result = tasks_store.merge([
        {"key": "BMW", "tasks": [
            {"title": "히트맵 수령", "detail": None, "status": "waiting"},
        ]},
    ], p)

    adapt = next(project for project in result["projects"]
                 if project["key"] == "Adapt")
    assert [task["title"] for task in adapt["tasks"]] == ["Meta 점검", "미결 작업"]


def test_save_is_atomic_no_tmp_left(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)
    leftovers = [filename for filename in os.listdir(tmp_path)
                 if filename != "tasks.json"]
    assert leftovers == []
