// D9 시연 앱 — 디지털 트윈 탭. /api/twin이 준 베이스 좌표(mm)로 작업 범위·로봇·카메라·물체·경로·놓을 곳 칸을 3D로 그린다.
// 그림만 그린다. 로봇은 「로봇 자세 읽기」(/api/test/robot, 움직이지 않음)를 누를 때만 접속한다.
import * as THREE from "three";
import { OrbitControls } from "./vendor/OrbitControls.js";

THREE.Object3D.DEFAULT_UP.set(0, 0, 1);  // 로봇 베이스처럼 Z가 위

const COLORS = { target: "#c2410c", other: "#5b7a8c", robot: "#3c4a55", tool: "#0f6c80", camera: "#6b3fa0", path: "#0f6c80", slot: "#1d6b3a", ws: "#8a98a3" };
const panel = document.getElementById("panel-twin");
const view = document.getElementById("twin-view");
const legend = document.getElementById("twin-legend");
const box = document.getElementById("twin-notice");

const renderer = new THREE.WebGLRenderer({ antialias: true });
renderer.setPixelRatio(window.devicePixelRatio);
renderer.setClearColor("#f7f9fa");
view.append(renderer.domElement);
const scene = new THREE.Scene();
const sun = new THREE.DirectionalLight("#ffffff", 1.4);
sun.position.set(300, -600, 1500);
scene.add(new THREE.HemisphereLight("#ffffff", "#c9d2d8", 2.2), sun);
const eye = new THREE.PerspectiveCamera(40, 1, 10, 20000);
const controls = new OrbitControls(eye, renderer.domElement);
controls.addEventListener("change", render);
let world = new THREE.Group();
let tool = null;  // 툴 끝 표시. 「로봇 자세 읽기」·「경로 재생」이 옮긴다
let data = null;
let model = null;  // 화면 속 HCR-3A: { dh, links: 링크 메쉬 7개 }. /api/twin/robot에서 처음 한 번 받는다
let playing = false;

function render() {
  renderer.render(scene, eye);
}

function resize() {
  const w = view.clientWidth, h = Math.round(Math.min(620, Math.max(380, w * 0.62)));
  renderer.setSize(w, h);
  eye.aspect = w / h;
  eye.updateProjectionMatrix();
  render();
}

const v3 = (p) => new THREE.Vector3(p[0], p[1], p[2]);
const mat = (color, extra = {}) => new THREE.MeshStandardMaterial({ color, roughness: 0.7, ...extra });

function line(points, color, dashed = false) {
  const geometry = new THREE.BufferGeometry().setFromPoints(points);
  const material = dashed ? new THREE.LineDashedMaterial({ color, dashSize: 18, gapSize: 10 }) : new THREE.LineBasicMaterial({ color });
  const l = new THREE.Line(geometry, material);
  if (dashed) l.computeLineDistances();
  return l;
}

/** 글자 판(항상 화면을 보고, 멀어져도 같은 크기). px는 그림 높이 560 px일 때 글자 판 높이. */
function label(text, at, color = "#16222b", px = 18) {
  const c = document.createElement("canvas");
  const g = c.getContext("2d");
  const font = '600 44px "Segoe UI", "Malgun Gothic", sans-serif';
  g.font = font;
  c.width = Math.ceil(g.measureText(text).width) + 28;
  c.height = 64;
  g.font = font;
  g.fillStyle = "rgba(255,255,255,0.88)";
  g.fillRect(0, 0, c.width, c.height);
  g.fillStyle = color;
  g.textBaseline = "middle";
  g.fillText(text, 14, 34);
  const texture = new THREE.CanvasTexture(c);
  texture.colorSpace = THREE.SRGBColorSpace;
  const s = new THREE.Sprite(new THREE.SpriteMaterial({ map: texture, depthTest: false, sizeAttenuation: false }));
  const height = (px * 2 * Math.tan((eye.fov * Math.PI) / 360)) / 560;
  s.scale.set((height * c.width) / c.height, height, 1);
  s.position.copy(at);
  s.renderOrder = 10;
  return s;
}

function tableZ(d) {
  const t = d.base_target && d.base_target.table_z_mm;
  return Number.isFinite(t) ? t : d.box[2][0] - 30;  // 작업대 Z를 모르면 작업 범위 바닥 조금 아래
}

function addWorkspace(d, z0) {
  const [x, y, z] = d.box;
  const corners = [[x[0], y[0]], [x[1], y[0]], [x[1], y[1]], [x[0], y[1]], [x[0], y[0]]];
  world.add(line(corners.map(([a, b]) => new THREE.Vector3(a, b, z[0])), COLORS.ws, true));
  world.add(line(corners.map(([a, b]) => new THREE.Vector3(a, b, z[1])), COLORS.ws, true));
  corners.slice(0, 4).forEach(([a, b]) => world.add(line([new THREE.Vector3(a, b, z[0]), new THREE.Vector3(a, b, z[1])], COLORS.ws, true)));
  world.add(label("작업 범위", new THREE.Vector3(x[1], y[1], z[1] + 30), COLORS.ws, 15));
  const span = Math.max(x[1], -x[0], y[1], -y[0], 400) * 2.4;
  const floor = new THREE.GridHelper(span, Math.round(span / 100), "#b9c4cb", "#dde3e7");
  floor.rotation.x = Math.PI / 2;
  floor.position.set((x[0] + x[1]) / 2 - 150, 0, z0);
  world.add(floor);
}

async function loadModel() {
  if (model) return model;
  const reply = await (await fetch("/api/twin/robot")).json();
  if (!reply.ok) return null;
  const links = reply.links.map((l) => {
    const g = new THREE.BufferGeometry();
    g.setAttribute("position", new THREE.Float32BufferAttribute(l.v, 3));
    g.setIndex(l.f);
    g.computeVertexNormals();
    const m = new THREE.Mesh(g, mat("#d3d7dc", { metalness: 0.15, roughness: 0.55 }));
    m.matrixAutoUpdate = false;
    return m;
  });
  model = { dh: reply.dh, links };
  return model;
}

/** D3 robot_view.link_frames와 같은 DH 계산: 관절값(°) 6개 → 받침과 링크 6개의 자리(4×4 7개). 마지막이 플랜지. */
function linkFrames(dh, q) {
  const frames = [new THREE.Matrix4()];
  dh.forEach(([a, alpha, d], i) => {
    const t = (q[i] * Math.PI) / 180, cq = Math.cos(t), sq = Math.sin(t), ca = Math.cos(alpha), sa = Math.sin(alpha);
    const step = new THREE.Matrix4().set(cq, -sq * ca, sq * sa, a * cq, sq, cq * ca, -cq * sa, a * sq, 0, sa, ca, d, 0, 0, 0, 1);
    frames.push(frames[frames.length - 1].clone().multiply(step));
  });
  return frames;
}

function addRobot(d) {
  world.add(new THREE.AxesHelper(180), label("로봇 베이스 (0, 0, 0)", new THREE.Vector3(0, -120, 80), COLORS.robot));
  tool = new THREE.Mesh(new THREE.SphereGeometry(14, 20, 14), mat(COLORS.tool));
  world.add(tool);
  if (model && d.home_joints) {
    world.add(...model.links);
    setJoints(d.home_joints, "촬영 대기 자세");
  } else {
    placeTool(d.home, "촬영 대기 자세(저장값)");  // 로봇 모양을 그릴 수 없으면 툴 끝만
  }
}

function setJoints(q, what) {
  const frames = linkFrames(model.dh, q);
  model.links.forEach((m, i) => {
    m.matrix.copy(frames[i]);
    m.matrixWorldNeedsUpdate = true;
  });
  const p = new THREE.Vector3().setFromMatrixPosition(frames[6]);
  placeTool([p.x, p.y, p.z], what);
}

function placeTool(pose, what) {
  tool.visible = Boolean(pose);
  if (!pose) return;
  tool.position.set(pose[0], pose[1], pose[2]);
  if (tool.userData.text && tool.userData.what === what) {  // 재생 중에는 글자 판을 다시 만들지 않고 옮기기만
    tool.userData.text.position.set(pose[0], pose[1], pose[2] + 70);
    return;
  }
  if (tool.userData.text) {
    world.remove(tool.userData.text);
    tool.userData.text.material.map.dispose();
  }
  tool.userData.text = label(`툴 끝 · ${what}`, new THREE.Vector3(pose[0], pose[1], pose[2] + 70), COLORS.tool);
  world.add(tool.userData.text);
  tool.userData.what = what;
}

/** 촬영 대기 자세 → 경유점 1~6 → 촬영 대기 자세를 관절값을 고르게 바꿔 가며 보여 준다. 화면 속 로봇만 움직인다. */
function play() {
  if (playing || !model || !data.home_joints || !data.path_joints.length) return;
  const stops = [data.home_joints, ...data.path_joints, data.home_joints];
  const names = ["촬영 대기 자세", ...data.path.slice(0, data.path_joints.length).map((p, i) => `${i + 1} ${p.name}`), "촬영 대기 자세"];
  const frames = [];
  for (let s = 1; s < stops.length; s += 1) {
    const a = stops[s - 1], b = stops[s];
    const count = Math.max(12, Math.ceil(Math.max(...a.map((v, i) => Math.abs(b[i] - v))) / 1.5));
    for (let k = 1; k <= count; k += 1) frames.push([a.map((v, i) => v + ((b[i] - v) * k) / count), names[s]]);
    for (let k = 0; k < 15; k += 1) frames.push([b, names[s]]);  // 경유점에서 잠깐 멈춘다
  }
  playing = true;
  document.getElementById("twin-play").disabled = true;
  let n = 0;
  const step = () => {
    setJoints(...frames[n]);
    render();
    n += 1;
    if (n < frames.length) return requestAnimationFrame(step);
    playing = false;
    document.getElementById("twin-play").disabled = false;
    writeLegend(data);
  };
  requestAnimationFrame(step);
}

function addCamera(cam, z0) {
  if (!cam) return;
  const p = v3(cam.position), look = v3(cam.look).normalize(), down = v3(cam.up).negate().normalize();
  const right = new THREE.Vector3().crossVectors(down, look).normalize();
  const tv = Math.tan((cam.fov_deg * Math.PI) / 360), th = tv * cam.aspect;
  const reach = look.z < -0.2 ? (z0 - p.z) / look.z : 400;  // 아래를 보면 작업대까지, 아니면 400 mm
  const corner = (a, b) => p.clone().addScaledVector(look, reach).addScaledVector(right, a * th * reach).addScaledVector(down, b * tv * reach);
  const c = [corner(-1, -1), corner(1, -1), corner(1, 1), corner(-1, 1)];
  c.forEach((q) => world.add(line([p, q], COLORS.camera)));
  world.add(line([...c, c[0]], COLORS.camera));
  const body = new THREE.Mesh(new THREE.BoxGeometry(90, 60, 50), mat(COLORS.camera));
  body.quaternion.setFromRotationMatrix(new THREE.Matrix4().makeBasis(right, down, look));
  body.position.copy(p);
  world.add(body, label(`카메라 (${cam.position.map((a) => a.toFixed(0)).join(", ")})`, p.clone().add(new THREE.Vector3(0, 0, 80)), COLORS.camera));
}

function addObjects(objects, z0) {
  objects.forEach((o) => {
    const h = Math.max(5, o.z_top_mm - z0);
    const color = o.target ? COLORS.target : COLORS.other;
    const m = new THREE.Mesh(new THREE.BoxGeometry(o.size_mm * 1.4, o.size_mm * 0.7, h), mat(color, { transparent: !o.target, opacity: o.target ? 1 : 0.8 }));
    m.position.set(o.x_mm, o.y_mm, z0 + h / 2);
    m.rotation.z = (o.yaw_deg * Math.PI) / 180;
    world.add(m, label(o.target ? `목표 · ${o.class} ${o.score.toFixed(2)}` : o.class, new THREE.Vector3(o.x_mm, o.y_mm, o.z_top_mm + 25), color, o.target ? 19 : 13));
  });
}

function addPath(path) {
  if (!path.length) return;
  world.add(line(path.map((p) => new THREE.Vector3(p.x_mm, p.y_mm, p.z_mm)), COLORS.path));
  path.forEach((p, i) => {
    const s = new THREE.Mesh(new THREE.SphereGeometry(10, 16, 12), mat(COLORS.path));
    s.position.set(p.x_mm, p.y_mm, p.z_mm);
    world.add(s, label(String(i + 1), new THREE.Vector3(p.x_mm + 24, p.y_mm, p.z_mm + 18), COLORS.path, 14));
  });
}

function addSlots(grid, slot) {
  grid.classes.forEach((c) => {
    const used = new Set(grid.used[c.name] || []);
    const size = Math.max(16, Math.min(Math.abs(c.grid?.dx_mm || 40), Math.abs(c.grid?.dy_mm || 40), 60) * 0.7);
    c.slots.forEach((s, k) => {
      const current = slot && slot.key === c.name && slot.index === k;
      const sq = new THREE.Mesh(new THREE.PlaneGeometry(size, size), mat(current ? COLORS.target : COLORS.slot, { transparent: true, opacity: used.has(k) ? 0.85 : current ? 0.6 : 0.18, side: THREE.DoubleSide }));
      sq.position.set(s.x_mm, s.y_mm, s.z_mm);
      world.add(sq);
    });
    if (c.slots.length) world.add(label(`놓을 곳 ${c.name}`, new THREE.Vector3(c.slots[0].x_mm, c.slots[0].y_mm, c.slots[0].z_mm + 50), COLORS.slot, 15));
  });
}

function aim(d, z0) {
  const [x, y, z] = d.box;
  const center = new THREE.Vector3((x[0] + x[1]) / 2 - 100, (y[0] + y[1]) / 2, z0 + 120);
  controls.target.copy(center);
  eye.position.set(center.x - 250, center.y - 1150, center.z + 700);
  if (d.camera) eye.far = Math.max(20000, d.camera.position[2] * 6);
  eye.updateProjectionMatrix();
  controls.update();
}

const fmt = (a) => a.map((n) => Number(n).toFixed(1)).join(", ");

function writeLegend(d) {
  const target = d.objects.find((o) => o.target);
  const rows = [
    ["로봇 툴 끝", tool.visible ? `${fmt([tool.position.x, tool.position.y, tool.position.z])} mm (${tool.userData.what})` : "촬영 대기 자세가 저장되어 있지 않습니다"],
    ["카메라", d.camera ? `${fmt(d.camera.position)} mm, 보는 방향 ${fmt(d.camera.look)}` : "T_base_cam.json을 읽지 못했습니다"],
    ["물체", `${d.objects.length}개${target ? ` · 목표 ${target.class} (${fmt([target.x_mm, target.y_mm, target.z_top_mm])}) mm` : ""}`],
    ["경로", d.path.length ? `경유점 ${d.path.length}개${d.slot ? ` → 놓을 칸 ${d.slot.name}` : ""}` : "아직 만들지 않았습니다"],
  ];
  legend.replaceChildren(...rows.map(([k, v]) => {
    const tr = document.createElement("tr");
    const th = document.createElement("th"), td = document.createElement("td");
    th.scope = "row";
    th.textContent = k;
    td.textContent = v;
    tr.append(th, td);
    return tr;
  }));
}

function show(kind, text) {
  box.className = `notice ${kind}`;
  box.textContent = text;
  box.hidden = !text;
}

async function load() {
  let reply;
  try {
    reply = await (await fetch("/api/twin")).json();
  } catch {
    reply = { ok: false, reason: "앱 서버에 연결하지 못했습니다." };
  }
  if (!reply.ok) return show("fail", reply.reason);
  data = reply;
  scene.remove(world);
  world = new THREE.Group();
  scene.add(world);
  const z0 = tableZ(data);
  await loadModel();
  addWorkspace(data, z0);
  addRobot(data);
  addCamera(data.camera, z0);
  addObjects(data.objects, z0);
  addPath(data.path);
  addSlots(data.grid, data.slot);
  aim(data, z0);
  writeLegend(data);
  show("info", data.notes.join(" "));
  resize();
}

async function readRobot() {
  const reply = await (await fetch("/api/test/robot", { method: "POST", headers: { "Content-Type": "application/json" }, body: "{}" })).json();
  if (!reply.ok) return show("fail", reply.reason);
  if (model && data.real) setJoints(reply.joints_deg, "지금 자세");  // 실제 장비: 로봇이 준 관절값 그대로
  else placeTool(reply.tool_pose, "지금 자세");
  writeLegend(data);
  show("ok", "로봇 자세를 읽었습니다. 로봇은 움직이지 않았습니다.");
  render();
}

new MutationObserver(() => { if (!panel.hidden) load(); }).observe(panel, { attributes: true, attributeFilter: ["hidden"] });
new ResizeObserver(() => { if (!panel.hidden) resize(); }).observe(view);
document.getElementById("twin-reload").addEventListener("click", load);
document.getElementById("twin-robot").addEventListener("click", () => data && readRobot());
document.getElementById("twin-play").addEventListener("click", () => data && play());
