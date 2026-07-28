# Task Widget — 바탕화면 할일 위젯

BMW·Adapt 미결 작업을 바탕화면에 상시 표시. 데이터는 `data/tasks.json` 하나.

## 실행
- 수동: `start_widget.vbs` 더블클릭 (콘솔 없음)
- 디버그: `C:\Users\milvus\anaconda3\python.exe widget.py`

## 부팅 자동시작 등록 (사용자 직접, 1회)
1. `Win+R` → `shell:startup` → 시작프로그램 폴더 열림
2. `start_widget.vbs`의 **바로가기**를 만들어 그 폴더에 붙여넣기

## 데이터 갱신
Claude Code에서 `/위젯` 실행 → daily 노트 기준으로 tasks.json 병합 갱신.
위젯이 떠 있으면 2초 내 자동 반영.

## 구조
- `widget.py` — pywebview 창 + JS 브리지 + tasks.json mtime 폴링(2초)
- `tasks_store.py` — tasks.json 읽기/쓰기/체크오프/병합 (유일한 접근 경로)
- `ui/` — HTML/CSS/JS (브라우저로 열면 mock 데이터로 UI 확인 가능)
- `data/tasks.json` — 할 일 데이터 / `data/config.json` — 창 위치·크기
- `tests/` — `python -m pytest tools/task-widget/tests -v`

## 스키마 (tasks.json)
`status`: `todo` | `waiting`(외부 대기 ⏳) | `done`(취소선, 다음 /위젯 갱신 때 제거)
`prev_status`: 내부 필드. toggle이 done 처리할 때 이전 status를 임시 저장해 두었다가
되돌릴 때(done → 이전 상태) 복원하는 용도.
설계 문서: `docs/superpowers/specs/2026-07-28-task-widget-design.md`
