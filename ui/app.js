const MOCK = {
  updated_at: "2026-07-28T00:00:00+09:00",
  projects: [
    { key: "BMW", tasks: [
      { id: "bmw-001", title: "브라우저 mock 항목", detail: "pywebview 밖에서만 보임", status: "waiting", done_at: null },
      { id: "bmw-002", title: "완료 예시", detail: null, status: "done", done_at: "2026-07-28T09:00:00+09:00" },
    ]},
    { key: "Adapt", tasks: [
      { id: "adapt-001", title: "mock 할 일", detail: null, status: "todo", done_at: null },
    ]},
  ],
};

function hasBridge() {
  return window.pywebview && window.pywebview.api;
}

function render(data) {
  const content = document.getElementById("content");
  const updated = document.getElementById("updated");
  content.innerHTML = "";
  if (!data || !Array.isArray(data.projects)) {
    updated.textContent = "";
    content.innerHTML =
      '<div class="empty-card">데이터 없음<br>Claude에서 <b>/위젯</b>을 실행해 주세요</div>';
    return;
  }
  updated.textContent = (data.updated_at || "").slice(5, 16).replace("T", " ");
  for (const project of data.projects) {
    const section = document.createElement("div");
    section.className = "project";
    const header = document.createElement("div");
    header.className = "project-header";
    header.textContent = project.key.toUpperCase();
    section.appendChild(header);
    for (const task of project.tasks) {
      section.appendChild(taskRow(task));
    }
    content.appendChild(section);
  }
}

function taskRow(task) {
  const row = document.createElement("label");
  row.className = "task" + (task.status === "done" ? " done" : "");
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = task.status === "done";
  box.addEventListener("change", () => toggle(task.id));
  const text = document.createElement("div");
  text.className = "text";
  const titleLine = document.createElement("div");
  titleLine.className = "title-line";
  titleLine.textContent = task.title;
  if (task.status === "waiting") {
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = "⏳";
    titleLine.appendChild(badge);
  }
  text.appendChild(titleLine);
  if (task.detail) {
    const detail = document.createElement("div");
    detail.className = "detail";
    detail.textContent = task.detail;
    text.appendChild(detail);
  }
  row.appendChild(box);
  row.appendChild(text);
  return row;
}

async function toggle(taskId) {
  if (!hasBridge()) {  // 브라우저 mock: 로컬에서만 토글
    for (const p of MOCK.projects) {
      for (const t of p.tasks) {
        if (t.id === taskId) t.status = t.status === "done" ? "todo" : "done";
      }
    }
    render(MOCK);
    return;
  }
  try {
    const data = await window.pywebview.api.toggle_task(taskId);
    render(data);
  } catch (err) {
    await refresh();  // 실패 시 체크박스를 파일 상태로 재동기화
  }
}

async function refresh() {  // 폴링 스레드가 evaluate_js로 호출
  if (!hasBridge()) { render(MOCK); return; }
  render(await window.pywebview.api.get_tasks());
}

window.addEventListener("pywebviewready", refresh);
if (!window.pywebview) refresh();
