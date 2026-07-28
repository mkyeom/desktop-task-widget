import json
import os
import sys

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
                    {"id": "adapt-001", "title": "Meta 43건 점검", "detail": None,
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


def test_toggle_marks_done_and_back(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)

    t = tasks_store.toggle("bmw-001", p)
    assert t["status"] == "done"
    assert t["done_at"] is not None

    t = tasks_store.toggle("bmw-001", p)          # 되돌리기
    assert t["status"] == "waiting"               # 이전 상태 복원
    assert t["done_at"] is None

    assert tasks_store.toggle("no-such-id", p) is None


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

    bmw = next(pr for pr in result["projects"] if pr["key"] == "BMW")
    by_title = {t["title"]: t for t in bmw["tasks"]}

    # 제목 일치 → 기존 id·status 보존 (daily의 status로 덮지 않음)
    assert by_title["히트맵 수령"]["id"] == "bmw-001"
    assert by_title["히트맵 수령"]["status"] == "waiting"
    # 목록에 없는 미완료 항목은 유지
    assert "쿼리 전환" in by_title
    # 신규 항목은 연번 발급
    assert by_title["새 작업"]["id"] == "bmw-003"
    # done인데 새 목록에 없는 항목은 제거
    adapt = next(pr for pr in result["projects"] if pr["key"] == "Adapt")
    assert adapt["tasks"] == []


def test_merge_keeps_projects_missing_from_input(tmp_path):
    p = str(tmp_path / "tasks.json")
    data = make_data()
    # Adapt에 미완료 항목을 하나 추가해 "project 자체가 통째로 보존"되는지 확인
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

    keys = [pr["key"] for pr in result["projects"]]
    assert "Adapt" in keys

    adapt = next(pr for pr in result["projects"] if pr["key"] == "Adapt")
    titles = [t["title"] for t in adapt["tasks"]]
    assert "미결 작업" in titles
    assert "Meta 43건 점검" in titles


def test_save_is_atomic_no_tmp_left(tmp_path):
    p = str(tmp_path / "tasks.json")
    tasks_store.save(make_data(), p)
    leftovers = [f for f in os.listdir(tmp_path) if f != "tasks.json"]
    assert leftovers == []
