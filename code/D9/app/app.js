"use strict";
// D9 시연 앱 화면. 서버(9_app.py)의 /api/만 부른다. 로봇을 움직이는 요청은 확인 창을 거친 뒤에만 보낸다.

const $ = (selector, root = document) => root.querySelector(selector);
const STATUS_TEXT = { ok: "통과", fail: "실패", warn: "경고" };
const STATUS_ICON = { ok: "i-ok", fail: "i-fail", warn: "i-warn", info: "i-wait" };
const STAGE_NAMES = ["촬영", "검출", "좌표변환", "경로", "동작"];

const state = { real: false, busy: false, plan: null, readyFailed: 0, minPairs: 3, pairs: 0, pairNames: [], pairWarnings: [], perPair: null, grid: null };
const SVG_NS = "http://www.w3.org/2000/svg";
const CLASS_COLORS = ["#0f6c80", "#7a4fb3", "#9a5b00", "#2f7d32"];

// ---------- 공통 ----------

function icon(name) {
  const svg = document.createElementNS(SVG_NS, "svg");
  svg.setAttribute("class", "ic");
  svg.setAttribute("aria-hidden", "true");
  const use = document.createElementNS(SVG_NS, "use");
  use.setAttribute("href", `#${name}`);
  svg.append(use);
  return svg;
}

function el(tag, props = {}, ...children) {
  const node = document.createElement(tag);
  Object.assign(node, props);
  node.append(...children.filter((c) => c !== null && c !== undefined));
  return node;
}

async function api(path, body) {
  const options = body === undefined ? {} : { method: "POST", headers: { "Content-Type": "application/json" }, body: JSON.stringify(body) };
  let response;
  try {
    response = await fetch(path, options);
  } catch {
    return { ok: false, reason: "앱 서버에 연결하지 못했습니다. 터미널에서 python 9_app.py가 켜져 있는지 확인하세요." };
  }
  try {
    return await response.json();
  } catch {
    return { ok: false, reason: `서버 응답을 읽지 못했습니다 (HTTP ${response.status}).` };
  }
}

/** 알림 상자: kind = ok | fail | warn | info. detail은 접어 둔 「자세히」에 들어간다. */
function notice(box, kind, title, body = "", detail = "") {
  box.className = `notice ${kind}`;
  box.tabIndex = -1;
  box.replaceChildren(icon(STATUS_ICON[kind]), el("p", { className: "notice-title", textContent: title }));
  if (body) box.append(el("p", { className: "notice-body", textContent: body }));
  if (detail) box.append(el("details", {}, el("summary", { textContent: "자세히 (오류 원문)" }), el("pre", { textContent: detail })));
  box.hidden = false;
}

/** 점검 문구의 `코드`를 <code>로 바꾼 노드 목록. */
function withCode(text) {
  return text.split("`").map((part, i) => (i % 2 ? el("code", { textContent: part }) : part));
}

/** 끈 버튼은 포커스를 잃는다. 끝난 뒤 그 버튼이 다시 켜졌으면 돌려주고, 아니면 지금 화면의 알림으로 옮긴다. */
function restoreFocus(back) {
  if (back instanceof HTMLElement && back.isConnected && back !== document.body && !back.disabled && !back.closest("[hidden]")) {
    back.focus();
    return;
  }
  const box = document.querySelector('.panel:not([hidden]) .notice:not([hidden])');
  if (box) box.focus();
}

/** 실행 중에는 모든 동작 버튼을 끄고 위 상태 줄에 무엇을 하는지 띄운다. */
async function busy(text, work) {
  const back = document.activeElement;
  state.busy = true;
  $("#busy-text").textContent = text;
  $("#busy").hidden = false;
  document.body.setAttribute("aria-busy", "true");
  refreshButtons();
  try {
    return await work();
  } finally {
    state.busy = false;
    $("#busy").hidden = true;
    document.body.removeAttribute("aria-busy");
    refreshButtons();
    setTimeout(() => restoreFocus(back), 0);  // 호출한 쪽이 알림을 다 쓴 뒤에 포커스를 옮긴다
  }
}

function confirmDialog(title, text, items, okLabel) {
  const dialog = $("#confirm");
  const opener = document.activeElement;
  $("#confirm-title").textContent = title;
  $("#confirm-text").textContent = text;
  $("#confirm-list").replaceChildren(...items.map((item) => el("li", { textContent: item })));
  $("#confirm-ok").textContent = okLabel;
  dialog.returnValue = "";
  dialog.showModal();
  return new Promise((resolve) => {
    dialog.addEventListener("close", () => {
      if (opener instanceof HTMLElement) opener.focus();
      resolve(dialog.returnValue === "ok");
    }, { once: true });
  });
}

// ---------- 상태·점검 ----------

async function loadState() {
  const data = await api("/api/state");
  if (!data.ok) return;
  state.real = data.real;
  document.body.classList.toggle("real", data.real);
  const mode = $("#mode");
  mode.textContent = data.real ? "실제 장비 모드 · 실제 로봇이 움직입니다" : "연습 모드 · 로봇은 움직이지 않습니다";
  mode.classList.toggle("real", data.real);
  $("#moved").textContent = data.moved;
}

function checkItem(item) {
  const status = el("span", { className: `status ${item.status}` }, icon(STATUS_ICON[item.status]), STATUS_TEXT[item.status]);
  const summary = el("summary", {}, status, el("span", { className: "check-title", textContent: `${item.id} ${item.title}` }), el("span", { className: "check-day", textContent: item.day }));
  const body = el("div", { className: "check-body" }, el("p", {}, ...withCode(item.reason)));
  if (item.fix) body.append(el("p", { className: "fix" }, "고치기: ", ...withCode(item.fix)));
  const details = el("details", { className: `check ${item.status}`, open: item.status !== "ok" }, summary, body);
  return el("li", {}, details);
}

async function loadReadiness() {
  $("#summary").textContent = "준비 점검을 읽는 중입니다.";
  const data = await api("/api/readiness");
  if (!data.items) {
    $("#summary").textContent = `준비 점검을 읽지 못했습니다: ${data.reason}`;
    return;
  }
  const warned = data.items.filter((i) => i.status === "warn").length;
  state.readyFailed = data.failed;
  if (data.failed) state.plan = null; // 점검이 실패가 되기 전에 만든 경로로는 움직이지 않는다. 고친 뒤 경로를 다시 만든다
  $("#check-list").replaceChildren(...data.items.map(checkItem));
  $("#summary").textContent = data.failed
    ? `필수 점검 ${data.total}개 중 ${data.passed}개 통과 · 실패 ${data.failed}개 — 고친 뒤 「다시 점검」`
    : `필수 점검 ${data.total}개 모두 통과${warned ? ` (경고 ${warned}개)` : ""} — 실행할 수 있습니다`;
  refreshButtons();
}

async function loadProgress() {
  const list = $("#progress-list");
  list.replaceChildren(el("li", { textContent: "제출 점검을 돌리는 중입니다…" }));
  const data = await busy("날마다 제출 점검을 돌리는 중", () => api("/api/progress"));
  if (!data.days) {
    list.replaceChildren(el("li", { textContent: data.reason }));
    return;
  }
  list.replaceChildren(...data.days.map((d) => el("li", {},
    el("strong", { textContent: d.day }),
    el("span", { className: `status ${d.ok ? "ok" : "warn"}` }, icon(d.ok ? "i-ok" : "i-warn"), d.ok ? "통과" : "남음"),
    el("span", { textContent: d.summary_last_line }))));
}

// ---------- 단계 줄 ----------

function setStage(name, kind, text) {
  const li = $(`#stages li[data-stage="${name}"]`);
  li.className = kind;
  $(".st-state", li).textContent = text;
}

function resetStages(text = "대기") {
  STAGE_NAMES.forEach((name) => setStage(name, "", text));
}

function showStages(stages) {
  resetStages();
  if (!state.real && stages.length && stages[0].name !== "촬영") setStage("촬영", "ok", "건너뜀 · 옮긴 뒤 장면");
  for (const s of stages) setStage(s.name, s.ok ? "ok" : "fail", s.ok ? (s.seconds ? `${s.seconds} s` : "통과") : "멈춤");
}

// ---------- 집어 옮기기 ----------

function fmt(value, digits = 1) {
  return typeof value === "number" ? value.toFixed(digits) : "—";
}

function showTarget(data) {
  if (!data.base && !data.target) {
    $("#target").replaceChildren(el("div", {}, el("dt", { textContent: "물체" }), el("dd", { textContent: "—" })));
    return;
  }
  const base = data.base || {};
  const found = data.target || {};
  const facts = [
    ["물체", base.name ?? found.name ?? "—"],
    ["점수", fmt(found.score, 2)],
    ["베이스 X", `${fmt(base.x_mm)} mm`],
    ["베이스 Y", `${fmt(base.y_mm)} mm`],
    ["가장 높은 곳 Z", `${fmt(base.z_mm)} mm`],
    ["물체 높이", `${fmt(base.height_mm)} mm`],
    ["손목 rz", `${fmt(data.grip_rz_deg)}°${base.yaw_base_deg === null ? " (둥근 물체, 돌리지 않음)" : ""}`],
    ["놓을 칸", data.slot ? data.slot.name : "—"],
  ];
  $("#target").replaceChildren(...facts.map(([k, v]) => el("div", {}, el("dt", { textContent: k }), el("dd", { textContent: v }))));
}

function showPath(rows) {
  const body = $("#path tbody");
  if (!rows || !rows.length) {
    body.replaceChildren(el("tr", {}, el("td", { colSpan: 8, className: "empty", textContent: "경로가 없습니다." })));
    return;
  }
  body.replaceChildren(...rows.map((r) => el("tr", { className: r.gripper ? "grip" : "" },
    el("td", { textContent: r.n }), el("td", { textContent: r.name }),
    el("td", { className: "num", textContent: fmt(r.x_mm) }), el("td", { className: "num", textContent: fmt(r.y_mm) }),
    el("td", { className: "num", textContent: fmt(r.z_mm) }), el("td", { className: "num", textContent: `${r.speed_mm_s} mm/s` }),
    el("td", { className: "num", textContent: r.expected_s === null ? "—" : fmt(r.expected_s) }),
    el("td", {}, r.gripper ? el("span", { className: "grip-tag", textContent: r.gripper }) : ""))));
}

function showShot() {
  const img = $("#shot");
  img.onload = () => {
    img.hidden = false;
    $("#shot-caption").textContent = "검출 결과. 주황 상자가 목표 물체, 회색은 다른 물체, 흰 사각형은 작업대 영역입니다.";
  };
  img.onerror = () => { img.hidden = true; };
  img.src = `/api/image/target?t=${Date.now()}`;
}

function showOverrides(used) {
  const box = $("#overrides");
  const keys = Object.entries(used || {});
  box.hidden = !keys.length;
  box.textContent = keys.length ? `D9 설정값 사용(pick_settings.json): ${keys.map(([k, v]) => `${k} ${v}`).join(", ")}` : "";
}

function prepared(data) {
  const box = $("#notice");
  showStages(data.stages || []);
  if (data.stages && data.stages.some((s) => s.name === "검출")) showShot();
  $("#moved").textContent = data.moved ?? $("#moved").textContent;
  $("#go-home").hidden = !data.need_home;
  if (data.base) showTarget(data);
  if (data.ok) {
    state.plan = data;
    showPath(data.path);
    showOverrides(data.overrides_used);
    const total = data.path.reduce((sum, r) => sum + (r.expected_s || 0), 0);
    notice(box, "ok", "경로 검사 통과 — 확인 후 「동작」을 누르세요",
      `물체 ${data.base.name} → 놓을 칸 ${data.slot.name}. 경유점 6개, 예상 ${total.toFixed(1)} s(첫 구간 제외).`);
  } else if (data.done) {
    setStage("검출", "ok", "남은 물체 없음");
    setStage("동작", "ok", `${data.moved}개 끝`);
    notice(box, "ok", `끝: ${data.moved}개 옮김`, "목표 물체가 더 없습니다. 다른 장면은 「새 장면으로 시작」, 실제 장비에서는 물체를 다시 놓고 찍습니다.");
  } else if (data.need_home) {
    notice(box, "warn", "촬영 대기 자세가 아닙니다", data.reason);
  } else {
    const where = data.stage ? `${data.stage} 단계에서 멈췄습니다` : "실행하지 못했습니다";
    notice(box, "fail", where, data.reason || "", data.detail || "");
  }
}

async function prepare(body) {
  state.plan = null;
  showPath([]);
  showTarget({});
  resetStages();
  setStage(state.real || body.new_scene ? "촬영" : "검출", "run", "도는 중");
  const data = await busy("촬영 → 검출 → 좌표 → 경로를 차례로 하는 중", () => api("/api/prepare", body));
  prepared(data);
}

async function go() {
  const p = state.plan;
  const total = p.path.reduce((sum, r) => sum + (r.expected_s || 0), 0);
  const yes = await confirmDialog(
    state.real ? "로봇을 움직입니다" : "연습 로봇으로 실행합니다",
    state.real ? "확인을 누르면 로봇이 바로 움직입니다. 이 화면으로는 멈출 수 없습니다." : "연습 모드라 실제 로봇은 움직이지 않습니다.",
    [
      `물체: ${p.base.name} (X ${fmt(p.base.x_mm)}, Y ${fmt(p.base.y_mm)}, 가장 높은 곳 Z ${fmt(p.base.z_mm)} mm)`,
      `놓을 곳: ${p.slot.name} (X ${fmt(p.slot.x_mm)}, Y ${fmt(p.slot.y_mm)} mm)`,
      `경유점 6개, 예상 ${total.toFixed(1)} s · 2번에서 그리퍼 닫기, 5번에서 열기`,
      "끝나면 촬영 대기 자세로 돌아옵니다",
      "멈추려면 펜던트 비상정지를 누릅니다",
    ],
    "동작",
  );
  if (!yes) return;
  state.plan = null;
  $("#estop").checked = false;
  setStage("동작", "run", "움직이는 중");
  $("#moving").hidden = !state.real;
  const data = await busy("로봇이 움직이는 중 — 멈추려면 펜던트 비상정지", () => api("/api/execute", { token: p.token, confirm: true, estop_ok: true }));
  $("#moving").hidden = true;
  executed(data);
}

function executed(data) {
  const box = $("#notice");
  if (data.ok) {
    setStage("동작", "ok", "완주");
    $("#moved").textContent = data.moved;
    notice(box, "ok", `옮겼습니다 (${data.moved}개째)`, `${data.slot.name} 칸에 놓았습니다. 다음 물체는 「촬영하고 경로 만들기」를 누르세요.`);
  } else {
    setStage("동작", "fail", "멈춤");
    notice(box, "fail", "동작이 멈췄습니다", data.reason || "", data.detail || "");
  }
}

async function goHome() {
  const yes = await confirmDialog("촬영 대기 자세로 보냅니다", "로봇이 지금 X, Y 그대로 위로 곧게 올라간 뒤 관절 이동으로 촬영 대기 자세에 갑니다.",
    ["로봇 주변에 아무도 없습니다", "멈추려면 펜던트 비상정지를 누릅니다"], "보내기");
  if (!yes) return;
  $("#moving").hidden = !state.real;
  const data = await busy("촬영 대기 자세로 가는 중", () => api("/api/home/go", { confirm: true, estop_ok: $("#estop").checked }));
  $("#moving").hidden = true;
  $("#go-home").hidden = data.ok;
  notice($("#notice"), data.ok ? "ok" : "fail", data.ok ? "촬영 대기 자세에 도착했습니다" : "보내지 못했습니다", data.reason || "", data.detail || "");
}

function refreshButtons() {
  const blocked = state.busy || state.readyFailed > 0;
  $("#prepare").disabled = blocked;
  $("#new-scene").disabled = blocked;
  const estop = $("#estop").checked;
  const ready = Boolean(state.plan && state.plan.ok) && !state.readyFailed;
  $("#go").disabled = state.busy || !ready || !estop;
  $("#go-home").disabled = state.busy || !estop;
  $("#go-box").classList.toggle("ready", ready && estop && !state.busy);
  $("#go-why").textContent = goWhy(ready, estop);
  document.querySelectorAll("#panel-calib .btn, #panel-grid .btn, #panel-test .btn").forEach((b) => { b.disabled = state.busy; });
  $("#grid-form button[type=submit]").disabled = state.busy || !state.grid || Boolean(state.grid.problem);
  $("#solve").disabled = state.busy || state.pairs < state.minPairs;
  $("#recheck").disabled = state.busy;
}

function goWhy(ready, estop) {
  if (state.busy) return "실행 중입니다. 끝날 때까지 기다리세요.";
  if (state.readyFailed) return `준비 점검 실패 ${state.readyFailed}개를 먼저 고칩니다. 왼쪽 빨간 항목을 보세요.`;
  if (!ready) return "「촬영하고 경로 만들기」로 경로를 만들고 검사를 통과해야 「동작」이 켜집니다.";
  if (!estop) return "비상정지 확인란을 체크하면 「동작」이 켜집니다. 물체마다 다시 체크합니다.";
  return "「동작」을 누르면 한 번 더 확인합니다.";
}

// ---------- 보정 ----------

/** 쌍 목록을 바꾼다. 쌍이 바뀌면 이전 계산 결과(쌍별 흩어짐)는 버린다. */
function showPairs(names, warnings) {
  state.pairNames = names;
  state.pairWarnings = warnings || [];
  state.perPair = null;
  state.pairs = names.length;
  $("#pair-count").textContent = names.length;
  $("#calib-result").hidden = true;
  renderPairRows();
  refreshButtons();
}

function pairRow(name, stamp, worst) {
  const warn = state.pairWarnings.find((w) => w.name === name);
  const err = state.perPair && state.perPair.get(name);
  const src = `/api/image/${name}?t=${stamp}`;
  const thumb = el("a", { href: src, target: "_blank", rel: "noopener" }, el("img", { src, alt: `${name} 사진`, className: "thumb", loading: "lazy", width: 160, height: 90 }));
  const variety = warn
    ? el("span", { className: "status warn" }, icon("i-warn"), `앞 자세와 ${warn.deg.toFixed(1)}° — 손목을 더 돌리세요`)
    : el("span", { className: "status ok" }, icon("i-ok"), "충분");
  const remove = el("button", { type: "button", className: "btn btn-quiet btn-small", textContent: "빼기" });
  remove.setAttribute("aria-label", `${name} 빼기`);
  remove.addEventListener("click", () => removePair(name));
  return el("tr", { className: worst ? "worst" : "" },
    el("td", { textContent: worst ? `${name} (가장 큼)` : name }), el("td", {}, thumb), el("td", {}, variety),
    el("td", { className: "num", textContent: err ? err.mm.toFixed(2) : "—" }), el("td", { className: "num", textContent: err ? err.deg.toFixed(2) : "—" }),
    el("td", {}, remove));
}

function renderPairRows() {
  const names = state.pairNames;
  $("#pair-wrap").hidden = !names.length;
  let worst = null;
  if (state.perPair) worst = [...state.perPair.values()].reduce((a, b) => (b.mm > a.mm ? b : a)).name;
  const stamp = Date.now();
  $("#pair-rows").replaceChildren(...names.map((name) => pairRow(name, stamp, name === worst)));
  document.querySelectorAll("#pair-rows .btn").forEach((b) => { b.disabled = state.busy; });
}

async function removePair(name) {
  const data = await busy(`${name}을 빼는 중`, () => api("/api/calib/remove", { name }));
  if (data.ok) showPairs(data.pairs, data.warnings);
  notice($("#calib-notice"), data.ok ? "ok" : "fail", data.reason || "", "", data.detail || "");
}

async function loadCalib() {
  const data = await api("/api/calib");
  if (!data.ok) return;
  state.minPairs = data.min_pairs;
  const form = $("#board-form");
  if (data.board) ["cols", "rows", "square_mm"].forEach((k) => { form.elements[k].value = data.board[k]; });
  $("#board-state").textContent = data.board ? `저장된 보드: ${data.board.cols} × ${data.board.rows}, 칸 ${data.board.square_mm} mm` : data.board_error;
  showPairs(data.pairs, data.warnings);
  const saved = data.saved;
  $("#saved-calib").textContent = saved && saved.setup === "eye_to_hand"
    ? `지금 D6/T_base_cam.json: ${saved.date} 보정, ${saved.n_pairs}쌍, 흩어짐 ${fmt(saved.err_mm, 2)} mm · ${fmt(saved.err_deg, 2)}°`
    : "지금 D6/T_base_cam.json은 eye-to-hand 보정 결과가 아닙니다.";
}

async function saveBoard(event) {
  event.preventDefault();
  const form = event.currentTarget;
  const body = Object.fromEntries(["cols", "rows", "square_mm"].map((k) => [k, Number(form.elements[k].value)]));
  body.cols = Math.trunc(body.cols);
  body.rows = Math.trunc(body.rows);
  const data = await busy("보드 값을 저장하는 중", () => api("/api/calib/board", body));
  $("#board-state").textContent = data.ok ? `저장된 보드: ${body.cols} × ${body.rows}, 칸 ${body.square_mm} mm` : data.reason;
}

async function shotPair() {
  const data = await busy("찍고 보드를 찾는 중", () => api("/api/calib/shot", {}));
  const box = $("#calib-notice");
  if (data.ok) {
    showPairs(data.pairs, data.warnings);
    notice(box, "ok", data.reason, "펜던트로 자세를 바꿔 다음 쌍을 찍습니다. 위치만 말고 손목 회전도 바꿉니다.");
  } else {
    notice(box, "fail", "이 자세는 저장하지 않았습니다", data.reason || "", data.detail || "");
  }
}

async function solve() {
  const data = await busy("보정을 계산하는 중", () => api("/api/calib/solve", {}));
  if (!data.ok) {
    notice($("#calib-notice"), "fail", "계산하지 못했습니다", data.reason || "", data.detail || "");
    return;
  }
  $("#calib-notice").hidden = true;
  $("#err-mm").textContent = data.err_mm.toFixed(2);
  $("#err-deg").textContent = data.err_deg.toFixed(2);
  state.perPair = new Map(data.per_pair.map((q) => [q.name, q]));
  renderPairRows();
  $("#calib-result").hidden = false;
}

async function saveCalib() {
  const yes = await confirmDialog("보정 결과를 저장합니다", "D6/T_base_cam.json을 이 결과로 바꿉니다. 지금 파일은 날짜를 붙인 이름으로 남깁니다.",
    [`흩어짐 최대 ${$("#err-mm").textContent} mm · ${$("#err-deg").textContent}°`, `${state.pairs}쌍으로 계산`], "저장");
  if (!yes) return;
  const data = await busy("보정 결과를 저장하는 중", () => api("/api/calib/save", { confirm: true }));
  notice($("#calib-notice"), data.ok ? "ok" : "fail", data.ok ? "저장했습니다" : "저장하지 않았습니다", data.reason || "", data.detail || "");
  if (data.ok) {
    await loadCalib();
    await loadReadiness();
  }
}

async function clearPairs() {
  const yes = await confirmDialog("찍은 쌍을 치웁니다", "지금까지 찍은 쌍을 calib 옆 폴더로 옮기고 처음부터 다시 찍습니다. 지우지는 않습니다.", [`${state.pairs}쌍을 옮깁니다`], "옮기기");
  if (!yes) return;
  const data = await busy("찍은 쌍을 옮기는 중", () => api("/api/calib/clear", {}));
  if (data.ok) showPairs([], []);
  notice($("#calib-notice"), data.ok ? "ok" : "fail", data.reason || "", "", data.detail || "");
}

async function saveHome() {
  const yes = await confirmDialog("촬영 대기 자세를 저장합니다", "지금 로봇의 관절값과 끝단 자세를 D6/robot.json의 home_joints_deg, home_tool_pose에 씁니다. 로봇은 움직이지 않습니다.",
    ["카메라 시야를 가리지 않는 자세입니다", "작업대 물체와 충분히 떨어져 있습니다"], "저장");
  if (!yes) return;
  const data = await busy("촬영 대기 자세를 저장하는 중", () => api("/api/home/save", { confirm: true }));
  notice($("#calib-notice"), data.ok ? "ok" : "fail", data.ok ? data.reason : "저장하지 않았습니다", data.ok ? `관절 ${data.joints_deg.join(", ")}°` : data.reason || "", data.detail || "");
  if (data.ok) await loadReadiness();
}

// ---------- 놓을 곳 격자 ----------

/** pick_engine.slot_position과 같은 규칙: X로 nx칸씩 한 줄을 채운다. 미리보기용이고, 저장할 때 서버가 같은 규칙으로 다시 검사한다. */
function slotsOf(first, grid) {
  const out = [];
  for (let k = 0; k < grid.nx * grid.ny; k++) {
    out.push({ x_mm: first.x_mm + (k % grid.nx) * grid.dx_mm, y_mm: first.y_mm + Math.floor(k / grid.nx) * grid.dy_mm });
  }
  return out;
}

function gridProblem(c, box) {
  const g = c.grid;
  if (!c.first) return "D7/place.json에 이 클래스의 첫 칸이 없습니다.";
  if (![g.nx, g.ny].every((n) => Number.isInteger(n) && n >= 1 && n <= 10)) return "칸 수는 1~10의 정수입니다.";
  if (![g.dx_mm, g.dy_mm].every((d) => Number.isFinite(d) && d !== 0)) return "간격은 0이 아닌 숫자(mm)입니다.";
  const bad = slotsOf(c.first, g).findIndex((s) => s.x_mm < box[0][0] || s.x_mm > box[0][1] || s.y_mm < box[1][0] || s.y_mm > box[1][1]);
  return bad < 0 ? "" : `${bad + 1}번 칸이 작업 범위 밖입니다. 간격 부호나 칸 수를 바꾸세요.`;
}

function gridField(c, i) {
  const g = c.grid || { nx: 3, ny: 2, dx_mm: -60, dy_mm: 60 };
  const input = (key, label, step, min) => el("label", {}, label,
    el("input", { type: "number", name: `${i}.${key}`, value: g[key], step, ...(min ? { min, max: 10 } : {}), inputMode: "decimal" }));
  const used = (state.grid.used[c.name] || []).length;
  const first = c.first ? `첫 칸 X ${fmt(c.first.x_mm)}, Y ${fmt(c.first.y_mm)}, Z ${fmt(c.first.z_mm)} mm` : "첫 칸 없음";
  const swatch = el("span", { className: "swatch" });
  swatch.style.background = CLASS_COLORS[i % CLASS_COLORS.length];
  return el("fieldset", { className: "grid-class" },
    el("legend", {}, swatch, c.name, c.from_default && c.grid ? " (공통값 사용 중)" : ""),
    el("p", { className: "hint", textContent: `${first} · 쓴 칸 ${used}개` }),
    el("div", { className: "grid-inputs" }, input("nx", "X 방향 칸 수", 1, 1), input("ny", "Y 방향 칸 수", 1, 1), input("dx_mm", "X 간격 (mm)", 1), input("dy_mm", "Y 간격 (mm)", 1)),
    el("p", { className: "grid-problem", id: `grid-problem-${i}` }));
}

function readGridForm() {
  const form = $("#grid-form");
  return state.grid.classes.map((c, i) => ({
    ...c, grid: Object.fromEntries(["nx", "ny", "dx_mm", "dy_mm"].map((k) => [k, Number(form.elements[`${i}.${k}`].value)])),
  }));
}

function svgEl(tag, attrs, text) {
  const node = document.createElementNS(SVG_NS, tag);
  Object.entries(attrs).forEach(([k, v]) => node.setAttribute(k, v));
  if (text !== undefined) node.textContent = text;
  return node;
}

/** 위에서 본 그림: 위 = X+, 왼쪽 = Y+. 작업 범위와 로봇 베이스(0, 0)가 다 들어오게 비율을 맞춘다. */
function drawGrid(classes) {
  const box = state.grid.box;
  const drawable = classes.filter((c) => c.first && !/^(칸 수|간격)/.test(gridProblem(c, box)));  // 칸을 계산할 수 없는 값은 그리지 않는다
  const slots = drawable.flatMap((c) => slotsOf(c.first, c.grid));
  const xs = [box[0][0], box[0][1], 0, ...slots.map((s) => s.x_mm)], ys = [box[1][0], box[1][1], 0, ...slots.map((s) => s.y_mm)];
  const xHi = Math.max(...xs) + 40, xLo = Math.min(...xs) - 40, yHi = Math.max(...ys) + 40, yLo = Math.min(...ys) - 40;
  const scale = 560 / Math.max(yHi - yLo, xHi - xLo);
  const px = (y) => (yHi - y) * scale, py = (x) => (xHi - x) * scale;
  const svg = $("#grid-svg");
  svg.setAttribute("viewBox", `0 0 ${((yHi - yLo) * scale).toFixed(0)} ${((xHi - xLo) * scale).toFixed(0)}`);
  const title = svg.querySelector("title");
  svg.replaceChildren(title);
  svg.append(svgEl("rect", { x: px(box[1][1]), y: py(box[0][1]), width: (box[1][1] - box[1][0]) * scale, height: (box[0][1] - box[0][0]) * scale, class: "ws" }));
  svg.append(svgEl("circle", { cx: px(0), cy: py(0), r: 9, class: "base" }), svgEl("text", { x: px(0) + 14, y: py(0) + 5, class: "lbl" }, "로봇 베이스"));
  classes.forEach((c, i) => {
    if (!drawable.includes(c)) return;
    const size = Math.max(8, Math.min(Math.abs(c.grid.dx_mm), Math.abs(c.grid.dy_mm), 60) * 0.7 * scale);
    const used = new Set(state.grid.used[c.name] || []);
    slotsOf(c.first, c.grid).forEach((s, k) => {
      const out = s.x_mm < box[0][0] || s.x_mm > box[0][1] || s.y_mm < box[1][0] || s.y_mm > box[1][1];
      const color = out ? "#a32020" : CLASS_COLORS[i % CLASS_COLORS.length];
      svg.append(svgEl("rect", {
        x: px(s.y_mm) - size / 2, y: py(s.x_mm) - size / 2, width: size, height: size, rx: 3,
        fill: used.has(k) ? color : "#ffffff", stroke: color, "stroke-width": k === 0 ? 3.5 : 2, "stroke-dasharray": out ? "4 3" : "",
      }));
      svg.append(svgEl("text", { x: px(s.y_mm), y: py(s.x_mm) + 4, class: used.has(k) ? "num on" : "num", fill: used.has(k) ? "#fff" : color }, out ? "!" : String(k + 1)));
    });
  });
}

function gridChanged() {
  const classes = readGridForm();
  classes.forEach((c, i) => {
    const problem = gridProblem(c, state.grid.box);
    const line = $(`#grid-problem-${i}`);
    line.replaceChildren(...(problem ? [icon("i-fail"), problem] : [icon("i-ok"), `${c.grid.nx * c.grid.ny}칸 모두 작업 범위 안`]));
    line.className = `grid-problem status ${problem ? "fail" : "ok"}`;
  });
  drawGrid(classes);
}

async function loadGrid() {
  const data = await api("/api/grid");
  if (!data.ok) return;
  state.grid = data;
  $("#grid-file").textContent = data.practice_file
    ? "지금 place_grid.json은 연습 기본값입니다(practice: true). 실제 장비 모드에서 저장해야 실제 장비 점검(M11)을 통과합니다."
    : "지금 place_grid.json은 실제 장비에서 정한 값입니다.";
  if (data.problem) {
    $("#grid-fields").replaceChildren(el("p", { className: "status fail" }, icon("i-fail"), ...withCode(data.problem)));
    refreshButtons();
    return;
  }
  refreshButtons();
  $("#grid-fields").replaceChildren(...data.classes.map(gridField));
  gridChanged();
}

async function saveGrid(event) {
  event.preventDefault();
  const by_class = Object.fromEntries(readGridForm().map((c) => [c.name, c.grid]));
  const data = await busy("격자를 저장하는 중", () => api("/api/grid/save", { by_class }));
  notice($("#grid-notice"), data.ok ? "ok" : "fail", data.ok ? "저장했습니다" : "저장하지 않았습니다", data.reason || "", data.detail || "");
  if (data.ok) {
    await loadGrid();
    await loadReadiness();
  }
}

// ---------- 장비 테스트 ----------

const TESTS = {
  robot: { path: "/api/test/robot", text: "로봇 상태를 읽는 중" },
  camera: { path: "/api/test/camera", text: "사진을 찍는 중" },
  gripper: {
    path: "/api/test/gripper", text: "그리퍼를 여닫는 중",
    ask: ["그리퍼를 열고 닫습니다", "그리퍼가 열림 → 닫힘 → 열림으로 움직입니다. 한 동작이 끝날 때까지 기다린 뒤 다음 동작을 합니다.", ["그리퍼 사이에 손이 없습니다", "비상정지 버튼 옆에 사람이 있습니다"], "여닫기"],
  },
  slots: {
    path: "/api/slots/reset", text: "칸을 비우는 중",
    ask: ["놓을 곳 칸을 모두 비웁니다", "앱이 기록한 「쓴 칸」을 지웁니다. 다음 물체는 첫 칸에 놓입니다.", ["실제 놓을 곳의 물체도 치웠습니다"], "비우기"],
  },
};

async function runTest(name) {
  const test = TESTS[name];
  if (test.ask && !(await confirmDialog(...test.ask))) return;
  const data = await busy(test.text, () => api(test.path, { confirm: true, estop_ok: true }));
  let body = "";
  if (data.tool_pose) body = `끝단 X ${fmt(data.tool_pose[0])}, Y ${fmt(data.tool_pose[1])}, Z ${fmt(data.tool_pose[2])} mm · 관절 ${data.joints_deg.map((a) => fmt(a)).join(", ")}°`;
  notice($("#test-notice"), data.ok ? "ok" : "fail", data.ok ? data.reason : "테스트 실패", data.ok ? body : data.reason || "", data.detail || "");
}

// ---------- 탭 ----------

function selectTab(tab) {
  document.querySelectorAll('[role="tab"]').forEach((t) => {
    const on = t === tab;
    t.setAttribute("aria-selected", String(on));
    t.tabIndex = on ? 0 : -1;
    document.getElementById(t.getAttribute("aria-controls")).hidden = !on;
  });
  tab.focus();
}

function tabKeys(event) {
  const tabs = [...document.querySelectorAll('[role="tab"]')];
  const i = tabs.indexOf(event.target);
  const next = { ArrowRight: i + 1, ArrowLeft: i - 1, Home: 0, End: tabs.length - 1 }[event.key];
  if (next === undefined) return;
  event.preventDefault();
  selectTab(tabs[(next + tabs.length) % tabs.length]);
}

// ---------- 시작 ----------

function wire() {
  document.querySelectorAll('[role="tab"]').forEach((t) => t.addEventListener("click", () => selectTab(t)));
  $(".tabs").addEventListener("keydown", tabKeys);
  $("#recheck").addEventListener("click", loadReadiness);
  $("#load-progress").addEventListener("click", loadProgress);
  $("#prepare").addEventListener("click", () => prepare({}));
  $("#new-scene").addEventListener("click", () => {
    const scene = Number($("#scene").value);
    prepare({ new_scene: true, scene: Number.isInteger(scene) && scene >= 0 ? scene : 0 });
  });
  $("#estop").addEventListener("change", refreshButtons);
  $("#go").addEventListener("click", go);
  $("#go-home").addEventListener("click", goHome);
  $("#board-form").addEventListener("submit", saveBoard);
  $("#shot-pair").addEventListener("click", shotPair);
  $("#solve").addEventListener("click", solve);
  $("#save-calib").addEventListener("click", saveCalib);
  $("#clear-pairs").addEventListener("click", clearPairs);
  $("#save-home").addEventListener("click", saveHome);
  $("#grid-form").addEventListener("submit", saveGrid);
  $("#grid-form").addEventListener("input", gridChanged);
  document.querySelectorAll("[data-test]").forEach((b) => b.addEventListener("click", () => runTest(b.dataset.test)));
}

wire();
loadState().then(loadReadiness).then(loadCalib).then(loadGrid);
