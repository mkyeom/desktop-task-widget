const PREFERENCES_KEY = "task-widget-form-defaults";

const DEFAULT_PREFIXES = [
  "Funnel Report", "Style Up", "Query Automation", "Settlement Autopilot",
  "Task Planner", "MCI Meta", "MCI Google", "Manual Upload",
];

const MOCK = {
  updated_at: "2026-07-28T19:33:00+09:00",
  projects: [
    { key: "BMW", tasks: [
      { id: "bmw-001", prefix: "Funnel Report", title: "Funnel Report_주간 KPI 검증", detail: "PDF 인쇄 결과까지 확인", status: "waiting", done_at: null },
      { id: "bmw-002", prefix: "Task Planner", title: "Task Planner_자동 시작 점검", detail: null, status: "todo", done_at: null },
    ]},
    { key: "Adapt", tasks: [
      { id: "adapt-001", prefix: "MCI Meta", title: "MCI Meta_백필 43건 점검", detail: "재개 검색어 확인", status: "todo", done_at: null },
    ]},
  ],
};

let latestData = null;
let editingTaskId = null;
let toastTimer = null;
let currentFilter = "active";
let searchQuery = "";

function hasBridge() {
  return window.pywebview && window.pywebview.api;
}

function loadFormDefaults() {
  try {
    return JSON.parse(localStorage.getItem(PREFERENCES_KEY)) || {};
  } catch (error) {
    return {};
  }
}

function saveFormDefaults(project, prefix) {
  try {
    localStorage.setItem(PREFERENCES_KEY, JSON.stringify({ project, prefix }));
  } catch (error) {
    // 저장소를 사용할 수 없어도 작업 추가는 계속 진행한다.
  }
}

function titleParts(task) {
  const prefix = String(task.prefix || "").trim().replace(/_+$/, "");
  let title = String(task.title || "").trim();
  if (prefix && title.toLowerCase().startsWith(`${prefix}_`.toLowerCase())) {
    title = title.slice(prefix.length + 1);
  }
  return { prefix, title };
}

function render(data) {
  latestData = data;
  const content = document.getElementById("content");
  const updated = document.getElementById("updated");
  const summary = document.getElementById("summary");
  content.innerHTML = "";
  updateOptions(data);

  if (!data || !Array.isArray(data.projects)) {
    updated.textContent = "";
    summary.textContent = "작업 0개";
    content.innerHTML = emptyState();
    return;
  }

  const tasks = data.projects.flatMap((project) => project.tasks || []);
  const activeCount = tasks.filter((task) => task.status !== "done").length;
  const doneCount = tasks.length - activeCount;
  summary.textContent = `진행 ${activeCount} · 최근 완료 ${doneCount}`;
  document.getElementById("active-count").textContent = activeCount;
  document.getElementById("done-count").textContent = doneCount;
  updated.textContent = formatUpdated(data.updated_at);
  updated.title = data.updated_at ? `마지막 변경 ${data.updated_at}` : "";

  for (const project of data.projects) {
    const visibleTasks = (project.tasks || []).filter((task) => {
      const matchesStatus = currentFilter === "done"
        ? task.status === "done"
        : task.status !== "done";
      const searchable = [task.prefix, task.title, task.detail]
        .filter(Boolean)
        .join(" ")
        .toLocaleLowerCase("ko-KR");
      return matchesStatus && searchable.includes(searchQuery);
    });
    if (visibleTasks.length === 0) continue;
    const section = document.createElement("section");
    section.className = "project";
    const header = document.createElement("div");
    header.className = "project-header";
    const projectName = document.createElement("span");
    projectName.textContent = project.key.toUpperCase();
    const projectCount = document.createElement("span");
    const openCount = visibleTasks.length;
    projectCount.className = "project-count";
    projectCount.textContent = `${openCount}`;
    header.append(projectName, projectCount);
    section.appendChild(header);
    for (const task of visibleTasks) {
      section.appendChild(taskRow(task, project.key));
    }
    content.appendChild(section);
  }

  if (!content.children.length) content.innerHTML = emptyState(currentFilter, Boolean(searchQuery));
}

function emptyState(filter = "active", searching = false) {
  if (searching) {
    return '<div class="empty-card"><strong>검색 결과가 없습니다.</strong><span>다른 업무명이나 상세 내용으로 찾아보세요.</span></div>';
  }
  if (filter === "done") {
    return '<div class="empty-card"><strong>최근 완료한 작업이 없습니다.</strong><span>완료한 작업은 24시간 동안 이곳에 표시됩니다.</span></div>';
  }
  return '<div class="empty-card"><strong>진행할 작업이 없습니다.</strong><span>새 작업을 추가해 오늘 할 일을 정리하세요.</span></div>';
}

function formatUpdated(value) {
  if (!value) return "";
  const time = value.slice(11, 16);
  return time ? `${time} 갱신` : "";
}

function taskRow(task, projectKey) {
  const row = document.createElement("div");
  row.className = "task" + (task.status === "done" ? " done" : "");
  const label = document.createElement("label");
  label.className = "task-main";
  const box = document.createElement("input");
  box.type = "checkbox";
  box.checked = task.status === "done";
  box.setAttribute("aria-label", `${task.title} ${box.checked ? "완료 취소" : "완료"}`);
  box.addEventListener("change", () => toggle(task.id, box.checked));

  const text = document.createElement("div");
  text.className = "text";
  const titleLine = document.createElement("div");
  titleLine.className = "title-line";
  const parts = titleParts(task);
  if (parts.prefix) {
    const prefix = document.createElement("span");
    prefix.className = "task-prefix";
    prefix.textContent = `${parts.prefix}_`;
    titleLine.appendChild(prefix);
  }
  const title = document.createElement("span");
  title.className = "task-title";
  title.textContent = parts.title;
  titleLine.appendChild(title);
  if (task.status === "waiting") {
    const badge = document.createElement("span");
    badge.className = "badge";
    badge.textContent = "대기";
    titleLine.appendChild(badge);
  }
  text.appendChild(titleLine);
  if (task.detail) {
    const detail = document.createElement("div");
    detail.className = "detail";
    detail.textContent = task.detail;
    text.appendChild(detail);
  }
  label.append(box, text);
  row.appendChild(label);

  const actions = document.createElement("div");
  actions.className = "task-actions";
  const editButton = document.createElement("button");
  editButton.type = "button";
  editButton.className = "task-action";
  editButton.textContent = "수정";
  editButton.setAttribute("aria-label", `${task.title} 수정`);
  editButton.addEventListener("click", () => openEditForm(task, projectKey));
  actions.appendChild(editButton);

  if (task.status === "done") {
    const deleteButton = document.createElement("button");
    deleteButton.type = "button";
    deleteButton.className = "task-action danger";
    deleteButton.textContent = "삭제";
    deleteButton.setAttribute("aria-label", `${task.title} 삭제`);
    deleteButton.addEventListener("click", () => removeTask(task.id, task.title));
    actions.appendChild(deleteButton);
  }
  row.appendChild(actions);
  return row;
}

async function toggle(taskId, checked) {
  if (!hasBridge()) {
    for (const project of MOCK.projects) {
      for (const task of project.tasks) {
        if (task.id !== taskId) continue;
        task.status = checked ? "done" : "todo";
        task.done_at = checked ? new Date().toISOString() : null;
      }
    }
    render(MOCK);
    showToast(checked ? "완료 처리했습니다." : "할 일로 되돌렸습니다.");
    return;
  }
  try {
    render(await window.pywebview.api.toggle_task(taskId));
    showToast(checked ? "완료 처리했습니다." : "할 일로 되돌렸습니다.");
  } catch (error) {
    await refresh();
    showToast("상태를 바꾸지 못했습니다. 다시 시도해 주세요.", true);
  }
}

async function addTask(projectKey, prefix, title, detail) {
  if (!hasBridge()) {
    let project = MOCK.projects.find(
      (item) => item.key.toLowerCase() === projectKey.toLowerCase()
    );
    if (!project) {
      project = { key: projectKey, tasks: [] };
      MOCK.projects.push(project);
    }
    const ids = project.tasks.map((task) => Number(task.id.split("-").pop())).filter(Number.isFinite);
    const next = Math.max(0, ...ids) + 1;
    project.tasks.push({
      id: `${project.key.toLowerCase()}-${String(next).padStart(3, "0")}`,
      prefix,
      title: `${prefix}_${title}`,
      detail: detail || null,
      status: "todo",
      done_at: null,
    });
    render(MOCK);
    return;
  }
  render(await window.pywebview.api.add_task(projectKey, prefix, title, detail || null));
}

async function updateTask(taskId, prefix, title, detail) {
  if (!hasBridge()) {
    for (const project of MOCK.projects) {
      const task = project.tasks.find((item) => item.id === taskId);
      if (task) {
        task.prefix = prefix;
        task.title = `${prefix}_${title}`;
        task.detail = detail || null;
      }
    }
    render(MOCK);
    return;
  }
  render(await window.pywebview.api.update_task(taskId, prefix, title, detail || null));
}

async function removeTask(taskId, title) {
  if (!window.confirm(`완료한 작업을 삭제할까요?\n${title}`)) return;
  if (!hasBridge()) {
    for (const project of MOCK.projects) {
      const index = project.tasks.findIndex((task) => task.id === taskId);
      if (index < 0) continue;
      const [deleted] = project.tasks.splice(index, 1);
      render(MOCK);
      showToast("완료한 작업을 삭제했습니다.", false, async () => {
        project.tasks.splice(index, 0, deleted);
        render(MOCK);
        showToast("삭제를 취소했습니다.");
      });
      return;
    }
    return;
  }
  try {
    const result = await window.pywebview.api.delete_task(taskId);
    if (!result.ok) throw new Error("delete rejected");
    render(result.data);
    showToast("완료한 작업을 삭제했습니다.", false, async () => {
      const restored = await window.pywebview.api.restore_task(
        result.project_key, result.task, result.index
      );
      if (!restored.ok) throw new Error("restore rejected");
      render(restored.data);
      showToast("삭제를 취소했습니다.");
    });
  } catch (error) {
    showToast("삭제하지 못했습니다. 다시 시도해 주세요.", true);
  }
}

function updateOptions(data) {
  const projectList = document.getElementById("project-list");
  const prefixList = document.getElementById("prefix-list");
  projectList.innerHTML = "";
  prefixList.innerHTML = "";
  const prefixes = new Set(DEFAULT_PREFIXES);
  for (const project of (data && data.projects) || []) {
    const projectOption = document.createElement("option");
    projectOption.value = project.key;
    projectList.appendChild(projectOption);
    for (const task of project.tasks || []) {
      if (task.prefix) prefixes.add(task.prefix);
    }
  }
  for (const prefix of prefixes) {
    const option = document.createElement("option");
    option.value = prefix;
    prefixList.appendChild(option);
  }
}

function openNewForm() {
  editingTaskId = null;
  const form = document.getElementById("task-form");
  const defaults = loadFormDefaults();
  form.reset();
  document.getElementById("project-input").disabled = false;
  document.getElementById("project-input").value = defaults.project || "";
  document.getElementById("prefix-input").value = defaults.prefix || "";
  document.getElementById("form-heading").textContent = "새 작업";
  document.getElementById("form-hint").textContent = "업무 종류와 할 일을 구분해 주세요.";
  document.getElementById("save-task").textContent = "추가";
  setFormOpen(true);
}

function openEditForm(task, projectKey) {
  editingTaskId = task.id;
  const parts = titleParts(task);
  document.getElementById("project-input").value = projectKey;
  document.getElementById("project-input").disabled = true;
  document.getElementById("prefix-input").value = parts.prefix;
  document.getElementById("title-input").value = parts.title;
  document.getElementById("detail-input").value = task.detail || "";
  document.getElementById("form-heading").textContent = "작업 수정";
  document.getElementById("form-hint").textContent = "업무 종류, 제목, 상세 내용을 바꿀 수 있습니다.";
  document.getElementById("save-task").textContent = "저장";
  updatePreview();
  setFormOpen(true);
}

function setFormOpen(open) {
  const form = document.getElementById("task-form");
  const button = document.getElementById("show-add");
  form.hidden = !open;
  button.hidden = open;
  button.setAttribute("aria-expanded", String(open));
  document.getElementById("form-error").textContent = "";
  if (open) {
    form.scrollIntoView({ block: "start" });
    const fields = editingTaskId
      ? [document.getElementById("prefix-input")]
      : [
          document.getElementById("project-input"),
          document.getElementById("prefix-input"),
          document.getElementById("title-input"),
        ];
    (fields.find((field) => !field.value.trim()) || fields[fields.length - 1]).focus();
  }
}

function closeForm() {
  editingTaskId = null;
  document.getElementById("task-form").reset();
  document.getElementById("project-input").disabled = false;
  document.getElementById("title-preview").textContent = "";
  setFormOpen(false);
}

function updatePreview() {
  const prefix = document.getElementById("prefix-input").value.trim().replace(/_+$/, "");
  const title = document.getElementById("title-input").value.trim().replace(/^_+/, "");
  const preview = document.getElementById("title-preview");
  preview.textContent = prefix && title ? `표시: ${prefix}_${title}` : "";
}

function showToast(message, isError = false, undoAction = null) {
  const toast = document.getElementById("toast");
  clearTimeout(toastTimer);
  toast.textContent = message;
  if (undoAction) {
    const undo = document.createElement("button");
    undo.type = "button";
    undo.textContent = "실행 취소";
    undo.addEventListener("click", async () => {
      clearTimeout(toastTimer);
      try {
        await undoAction();
      } catch (error) {
        showToast("삭제를 취소하지 못했습니다.", true);
      }
    });
    toast.appendChild(undo);
  }
  toast.className = isError ? "show error" : "show";
  toastTimer = setTimeout(() => { toast.className = ""; }, undoAction ? 6000 : 2400);
}


document.getElementById("task-search").addEventListener("input", (event) => {
  searchQuery = event.target.value.trim().toLocaleLowerCase("ko-KR");
  if (latestData) render(latestData);
});
document.getElementById("filters").addEventListener("click", (event) => {
  const button = event.target.closest("[data-filter]");
  if (!button) return;
  currentFilter = button.dataset.filter;
  for (const item of document.querySelectorAll(".filter")) {
    const selected = item === button;
    item.classList.toggle("active", selected);
    item.setAttribute("aria-pressed", String(selected));
  }
  if (latestData) render(latestData);
});
document.getElementById("show-add").addEventListener("click", openNewForm);
document.getElementById("cancel-form").addEventListener("click", closeForm);
document.getElementById("prefix-input").addEventListener("input", updatePreview);
document.getElementById("title-input").addEventListener("input", updatePreview);
document.getElementById("close-window").addEventListener("click", async () => {
  if (hasBridge()) await window.pywebview.api.close_window();
  else window.close();
});
document.addEventListener("keydown", (event) => {
  const formOpen = !document.getElementById("task-form").hidden;
  if (event.key === "Escape" && formOpen) closeForm();
  if (event.key === "/" && !formOpen && document.activeElement !== document.getElementById("task-search")) {
    event.preventDefault();
    document.getElementById("task-search").focus();
  }
  if ((event.ctrlKey || event.metaKey) && event.key.toLowerCase() === "n") {
    event.preventDefault();
    openNewForm();
  }
});
document.getElementById("task-form").addEventListener("submit", async (event) => {
  event.preventDefault();
  const project = document.getElementById("project-input").value.trim();
  const prefix = document.getElementById("prefix-input").value.trim().replace(/_+$/, "");
  const title = document.getElementById("title-input").value.trim().replace(/^_+/, "");
  const detail = document.getElementById("detail-input").value.trim();
  const error = document.getElementById("form-error");
  if (!project || !prefix || !title) {
    error.textContent = "프로젝트, 업무 종류, 업무명을 모두 입력해 주세요.";
    return;
  }
  const wasEditing = Boolean(editingTaskId);
  try {
    if (wasEditing) await updateTask(editingTaskId, prefix, title, detail);
    else {
      await addTask(project, prefix, title, detail);
      saveFormDefaults(project, prefix);
    }
    closeForm();
    showToast(wasEditing ? "작업을 수정했습니다." : "새 작업을 추가했습니다.");
  } catch (error) {
    error.textContent = wasEditing
      ? "수정하지 못했습니다. 입력 내용을 확인하고 다시 시도해 주세요."
      : "추가하지 못했습니다. 입력 내용을 확인하고 다시 시도해 주세요.";
  }
});

async function refresh() {
  if (!hasBridge()) { render(MOCK); return; }
  try {
    render(await window.pywebview.api.get_tasks());
  } catch (error) {
    showToast("작업 목록을 불러오지 못했습니다.", true);
  }
}

window.addEventListener("pywebviewready", refresh);
if (!window.pywebview) refresh();
