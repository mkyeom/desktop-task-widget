# Task Widget

BMW와 Adapt의 미완료 업무를 바탕화면에 계속 띄워 두는 Windows 작업 위젯입니다.
작업 데이터는 `data/tasks.json`에 저장하며, 위젯에서 추가·수정·완료·삭제할 수 있습니다.

## 주요 기능

- 프로젝트별 작업 목록과 진행/최근 완료 개수 표시
- 제목·prefix·상세 내용 즉시 검색과 진행/최근 완료 필터
- `업무 종류_업무명` 형식의 제목과 바로 아래 상세 내용 표시
- 위젯에서 작업 추가 및 수정
- 체크박스로 완료/미완료 전환
- 완료 작업은 24시간 동안 표시한 뒤 자동으로 숨김(데이터는 보존)
- 외부에서 `tasks.json`을 바꾸면 2초 이내 자동 반영
- 창 위치와 크기 자동 저장

삭제는 완료된 작업에만 허용하며, 삭제 직후 6초 동안 `실행 취소`할 수 있습니다.

## 요구 사항

- Windows
- Python 3
- [pywebview](https://pywebview.flowrl.com/)

```powershell
C:\Users\milvus\anaconda3\python.exe -m pip install pywebview
```

## 실행

콘솔 없이 실행하려면 `start_widget.vbs`를 더블클릭합니다.

```powershell
C:\Users\milvus\anaconda3\python.exe widget.py
```

컴퓨터를 켤 때 자동 실행하려면:

1. `Win + R`을 누르고 `shell:startup`을 입력합니다.
2. 열린 시작프로그램 폴더에 `start_widget.vbs` 바로가기를 넣습니다.

## 사용 방법

1. `새 작업`을 누릅니다.
2. 프로젝트를 선택하거나 새 프로젝트명을 입력합니다.
3. `업무 종류`에 작업의 묶음 이름을 입력합니다. 예: `Funnel Report`
4. 업무명과 선택 사항인 상세 내용을 입력합니다.
5. 저장될 제목을 미리 확인하고 `추가`를 누릅니다.
6. 작업이 많으면 검색창에서 제목, 업무 종류, 상세 내용으로 찾습니다.
7. 수정이 필요하면 작업 오른쪽의 수정을 누릅니다.
8. 끝난 작업은 체크박스로 완료 처리합니다.
9. 완료된 작업은 `최근 완료`에서 확인합니다. 24시간이 지나면 데이터는 남지만 위젯에서는 자동으로 숨겨집니다.
10. 완료된 작업은 오른쪽의 `삭제`로 제거할 수 있으며, 삭제 직후에는 `실행 취소`할 수 있습니다.

완료를 취소하면 완료 전 상태(`todo` 또는 `waiting`)로 돌아갑니다.
빠른 키:

- `/`: 검색창으로 이동
- `Ctrl+N`: 새 작업 열기
- `Esc`: 작업 입력 닫기

## 업무 내용 수집 방식

위젯 자체는 메일, 웹페이지, 일일 업무 노트를 직접 스크래핑하지 않습니다. 업무 수집은 Codex의 `$task-widget-sync` 스킬이 담당하고, 위젯은 정리된 결과를 `tasks_store.merge()`로 병합해 표시합니다.

```text
$task-widget-sync 업무 정리해서 위젯에 반영해줘
```

스킬은 다음 순서로 동작합니다.

1. 현재 `data/tasks.json`을 먼저 읽어 기존 상태와 제목을 기준으로 삼습니다.
2. BMW와 Adapt의 최신 업무 노트에서 미완료 업무만 추립니다.
3. 새 작업 제목을 `업무 종류_업무명` 형식으로 정리합니다.
4. 드라이런으로 추가·유지·제거 대상을 검토합니다.
5. 기존 미완료 작업을 보존하면서 새 목록을 병합합니다.
6. 실행 중인 위젯이 파일 변경을 감지해 화면을 자동 갱신합니다.

병합 규칙:

- 같은 작업은 기존 `id`, `status`, `done_at`을 유지하고 상세 내용만 갱신합니다.
- 새 목록에 없더라도 기존 미완료 작업은 유지합니다.
- 새 목록에서 빠진 완료 작업은 제거합니다.
- 입력에 없는 프로젝트는 그대로 유지합니다.

## 개발 및 GitHub 반영 규칙

개발한 변경은 작업 단위마다 즉시 커밋하고 GitHub에 푸시합니다.

1. 기능, 버그 수정, 문서 변경을 서로 관련된 최소 작업 단위로 나눕니다.
2. 각 작업이 끝날 때 관련 테스트를 실행합니다.
3. 테스트를 통과한 변경만 별도 커밋합니다.
4. 커밋 직후 현재 브랜치를 `origin`에 푸시합니다.
5. 서로 무관한 변경을 한 커밋에 섞지 않습니다.
6. 강제 푸시(`--force`)는 사용하지 않습니다.
7. 비밀 정보와 로컬 데이터인 `data/tasks.json`, `data/config.json`은 커밋하지 않습니다.

권장 커밋 형식:

```text
feat: 사용자 기능 추가
fix: 오류 수정
style: 사용자 경험 개선
docs: 문서 수정
test: 테스트 추가
```

## 프로젝트 구조

```text
task-widget/
├─ widget.py              # pywebview 창, JS API, 파일 변경 감지
├─ tasks_store.py         # 작업 읽기·저장·추가·수정·완료·삭제·병합
├─ start_widget.vbs       # 콘솔 없는 실행 스크립트
├─ ui/
│  ├─ index.html
│  ├─ app.js
│  └─ style.css
├─ data/
│  ├─ tasks.json          # 작업 데이터(로컬)
│  └─ config.json         # 창 위치와 크기(로컬)
└─ tests/
   └─ test_tasks_store.py
```

## 데이터 형식

```json
{
  "updated_at": "2026-07-28T19:30:00+09:00",
  "projects": [
    {
      "key": "BMW",
      "tasks": [
        {
          "id": "bmw-001",
          "prefix": "Funnel Report",
          "title": "Funnel Report_정산 결과 검증",
          "detail": "7월 데이터 기준",
          "status": "todo",
          "done_at": null
        }
      ]
    }
  ]
}
```

`status` 값:

- `todo`: 진행할 작업
- `waiting`: 다른 사람의 응답 등을 기다리는 작업
- `done`: 완료된 작업

## 테스트

```powershell
python -m pytest tests -v --basetemp .test-tmp
node --check ui/app.js
```
