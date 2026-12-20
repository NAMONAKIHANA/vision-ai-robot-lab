"""D9 시연 앱 — D1~D8 결과를 읽어 점검하고, 촬영 → 검출 → 경로 → 확인 → 동작으로 물체를 집어 옮긴다.

실행: python 9_app.py            연습 모드 (연습 장면·연습 로봇·연습 그리퍼. 아무것도 움직이지 않는다)
      python 9_app.py real       실제 장비 모드 (카메라, HCR-3A, 그리퍼. 조가 스스로 실행한다)
      python 9_app.py real nooffset   D6 보정(offset.json)을 빼고 간다. offset.json이 없을 때 실제 장비를 보정 없이 움직이는 방법이다. 준비 점검 M7이 경고로 알린다
      --port 8765                다른 포트로 연다
      --no-browser               브라우저를 자동으로 열지 않는다
- 이 컴퓨터(127.0.0.1)에서만 열린다. 화면은 app/ 폴더, API는 /api/ 아래다
- 로봇은 화면의 「동작」(경로 검사 통과 + 비상정지 확인 + 확인 번호)과 「촬영 대기 자세로 보내기」에서만 움직인다
- 한 번에 한 요청만 실행한다. 실행 중 다른 요청은 「실행 중」으로 거절한다
- 학생 파일은 사람이 「저장」을 누를 때만 쓴다: ../D6/T_base_cam.json(보정), ../D6/robot.json의 홈 필드(촬영 대기 자세), place_grid.json(놓을 곳 격자)
- 실제 장비 모드는 「동작」 한 번마다 demo_log.csv에 한 줄을 더한다(실습 3 시연 기록). 연습 모드는 demo_log.csv를 건드리지 않는다
"""

import csv
import importlib.util
import json
import math
import re
import sys
import threading
import time
import traceback
import webbrowser
from datetime import datetime
from http.server import SimpleHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path
from types import ModuleType
from typing import ClassVar
from urllib.parse import urlparse

import cv2
import numpy as np

import calib
import pick_engine
import readiness

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent  # code/
APP_DIR = HERE / "app"
HOST = "127.0.0.1"
PORT = 8765
BODY_MAX = 64 * 1024
OBJECT_MM = 3.0  # 연습 장면 지우기: 바닥보다 이만큼 높거나 depth가 빈 픽셀을 물체로 본다
BUSY = "실행 중입니다. 지금 실행이 끝난 뒤 다시 누르세요."
NOT_CONFIRMED = "확인이 빠졌습니다. 비상정지 버튼 옆에 사람이 있는지 확인하고 다시 누르세요. 로봇은 움직이지 않았습니다."
# 연습 보정: 카메라가 작업대 1 m 위에서 아래를 보고, 보드가 플랜지 60 mm 아래에 붙어 있다고 둔 모사 정답
PRACTICE_T_BASE_CAM = np.array([[1.0, 0, 0, 500.0], [0, -1.0, 0, 0], [0, 0, -1.0, 1000.0], [0, 0, 0, 1.0]])
PRACTICE_T_FLANGE_BOARD = np.array([[1.0, 0, 0, -40.0], [0, 1.0, 0, -30.0], [0, 0, 1.0, 60.0], [0, 0, 0, 1.0]])
PRACTICE_K = np.array([[900.0, 0, 640.0], [0, 900.0, 360.0], [0, 0, 1.0]])  # 연습 보드 사진을 그릴 모사 카메라(1280×720)
PRACTICE_BOARD = {"type": "chessboard", "cols": 9, "rows": 6, "square_mm": 25.0}  # calib_board.json이 없을 때 연습 사진용
PAIR_NAME = re.compile(r"pair_\d{3,}")
GRID_MAX = 10  # 격자 한 변의 칸 수 상한(화면 입력 실수로 수천 칸을 계산하지 않게)


class Reply(Exception):
    """요청을 여기서 끝내고 학생 말 한 줄로 답한다(로봇·파일은 그대로)."""

    def __init__(self, reason: str, status: int = 200) -> None:
        super().__init__(reason)
        self.reason, self.status = reason, status


def _load(path: Path, name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(name, path)
    if spec is None or spec.loader is None:
        raise Reply(f"{path.as_posix()}가 없습니다.")
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def erase_target(sample_dir: Path, u: float, v: float) -> int:
    """연습 장면에서 (u, v)에 있는 물체를 바닥으로 지운다(로봇이 옮긴 것처럼). 지운 픽셀 수를 돌려준다.

    물체 = 바닥 depth보다 OBJECT_MM 이상 높거나 depth가 빈 픽셀 중 (u, v)와 이어진 덩어리. 옆 물체와 붙어 있으면 함께 지워진다.
    """
    color = cv2.imread(str(sample_dir / "scene_color.png"))
    depth = cv2.imread(str(sample_dir / "scene_depth.tiff"), cv2.IMREAD_UNCHANGED)
    floor = cv2.imread(str(sample_dir / "floor_depth.tiff"), cv2.IMREAD_UNCHANGED)
    if color is None or depth is None or floor is None:
        raise Reply("연습 장면 파일(scene_color.png, scene_depth.tiff, floor_depth.tiff)이 없습니다. 「새 장면」으로 다시 시작하세요.")
    with np.errstate(invalid="ignore"):
        raised = ~np.isfinite(depth) | (floor - depth > OBJECT_MM)
    raised = cv2.morphologyEx(raised.astype(np.uint8), cv2.MORPH_CLOSE, np.ones((5, 5), np.uint8))
    _, labels = cv2.connectedComponents(raised)
    label = labels[round(v), round(u)]
    if label == 0:
        raise Reply(f"연습 장면의 (u {u:.0f}, v {v:.0f})에서 물체를 찾지 못해 지우지 못했습니다. 「새 장면」으로 다시 시작하세요.")
    mask = cv2.dilate((labels == label).astype(np.uint8), np.ones((7, 7), np.uint8)) > 0
    new_color, new_depth = pick_engine.erase_object(color, depth, floor, mask)
    cv2.imwrite(str(sample_dir / "scene_color.png"), new_color)
    cv2.imwrite(str(sample_dir / "scene_depth.tiff"), new_depth)
    return int(mask.sum())


def _pose_rt(t: np.ndarray) -> tuple[np.ndarray, np.ndarray]:
    return cv2.Rodrigues(np.asarray(t[:3, :3], dtype=float))[0], np.asarray(t[:3, 3], dtype=float)


def draw_board_axes(image: np.ndarray, t_cam_board: np.ndarray, k: np.ndarray, square_mm: float) -> np.ndarray:
    """찾은 보드 자세를 사진에 축으로 그린다(빨강 X, 초록 Y, 파랑 Z). 축이 보드 모서리에 붙어 있으면 자세가 맞다."""
    rvec, tvec = _pose_rt(t_cam_board)
    cv2.drawFrameAxes(image, k, np.zeros(5), rvec, tvec, 3 * square_mm, 3)
    return image


def board_photo(t_cam_board: np.ndarray, board: dict, k: np.ndarray = PRACTICE_K) -> np.ndarray:
    """연습 보정용 모사 사진: 보드를 카메라 기준 자세 t_cam_board로 본 흑백 체스판(회색 바탕 1280×720)."""
    image = np.full((720, 1280, 3), 90, np.uint8)
    s, rvec, tvec = float(board["square_mm"]), *_pose_rt(t_cam_board)

    def quad(x0: float, y0: float, x1: float, y1: float) -> np.ndarray:
        corners = np.array([[x0, y0, 0], [x1, y0, 0], [x1, y1, 0], [x0, y1, 0]], dtype=float)
        return cv2.projectPoints(corners, rvec, tvec, k, np.zeros(5))[0].reshape(-1, 2).round().astype(np.int32)

    cv2.fillConvexPoly(image, quad(-1.5 * s, -1.5 * s, (board["cols"] + 0.5) * s, (board["rows"] + 0.5) * s), (255, 255, 255))
    for i in range(board["cols"] + 1):  # 안쪽 모서리가 cols개면 칸은 cols+1개
        for j in range(board["rows"] + 1):
            if (i + j) % 2 == 0:
                cv2.fillConvexPoly(image, quad((i - 1) * s, (j - 1) * s, i * s, j * s), (0, 0, 0))
    return draw_board_axes(image, t_cam_board, k, s)


def photo_fill(photo: Path, mask: Path) -> str | None:
    """작업대에 펼친 사진에서 목표 물체를 들어낸 자리를 덮을 색(#rrggbb): 마스크 바깥 둘레 띠(폭 7 px)의 가운데 값.

    마스크(D5 target_mask.png)가 없거나 비었거나 사진과 크기가 다르면 None이고, 그러면 디지털 트윈은 사진 속 물체를 옮기지 않는다.
    """
    img, region = cv2.imread(str(photo)), cv2.imread(str(mask), cv2.IMREAD_GRAYSCALE)
    if img is None or region is None or region.shape != img.shape[:2]:
        return None
    ring = (cv2.dilate(region, np.ones((15, 15), np.uint8)) > 0) & (region == 0)
    if not region.any() or not ring.any():
        return None
    b, g, r = (int(v) for v in np.median(img[ring], axis=0))
    return f"#{r:02x}{g:02x}{b:02x}"


def twin_objects(csv_path: Path, k: dict, t: np.ndarray, target_uv: tuple[float, float] | None) -> list[dict]:
    """D5 objects.csv의 물체마다 베이스 좌표 (가운데 X, Y, 위Z), 크기, 긴 쪽 방향. depth가 없는 물체는 뺀다.

    디지털 트윈 그림용 근사다: 크기는 √넓이(px)를 mm로 바꾼 한 변, 방향은 사진의 긴 쪽 각도를 베이스로 옮긴 것.
    """
    if not csv_path.exists():
        return []

    def to_base(u: float, v: float, z: float) -> np.ndarray:
        return t[:3, :3] @ np.array([(u - k["cx"]) * z / k["fx"], (v - k["cy"]) * z / k["fy"], z]) + t[:3, 3]

    out = []
    with open(csv_path, encoding="utf-8") as f:
        for row in csv.DictReader(f):
            u, v, z_top, angle, area = (float(row[c]) for c in ("u", "v", "z_top_mm", "angle_deg", "area_px"))
            if not math.isfinite(z_top):
                continue
            c = to_base(u, v, z_top)
            a = math.radians(angle)
            d = to_base(u + 10 * math.cos(a), v + 10 * math.sin(a), z_top) - c
            out.append({
                "no": int(row["no"]), "class": row["class"], "score": float(row["score"]),
                "x_mm": round(float(c[0]), 1) + 0.0, "y_mm": round(float(c[1]), 1) + 0.0, "z_top_mm": round(float(c[2]), 1) + 0.0,
                "size_mm": round(math.sqrt(area) * z_top / k["fx"], 1), "yaw_deg": round(math.degrees(math.atan2(d[1], d[0])), 1) + 0.0,
                "target": target_uv is not None and abs(u - target_uv[0]) <= 1 and abs(v - target_uv[1]) <= 1,
            })
    return out


def _read_json(path: Path) -> dict | None:
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def _confirmed(body: dict) -> None:
    if body.get("estop_ok") is not True or body.get("confirm") is not True:
        raise Reply(NOT_CONFIRMED)


class App:
    """요청 하나를 처리하는 함수들과 실행 사이에 남는 상태(옮긴 수, 연습 장면 재사용, 보정 결과)."""

    def __init__(self, root: Path, real: bool, nooffset: bool = False) -> None:
        self.root, self.real, self.nooffset = Path(root), real, nooffset
        self.lock = threading.Lock()
        self.moved = 0
        self.reuse_scene = False  # 연습: 옮긴 물체를 지운 장면을 다시 검출한다(새로 만들면 물체가 되살아난다)
        self.target_path: Path | None = None
        self.calib_result: dict | None = None
        self.run_all = _load(self.root / "D8" / "2_run_all.py", "_d9_app_run_all")
        self.log_demo = real  # 실제 장비 실행만 시연 기록에 남긴다. 연습 모드는 demo_log.csv를 쓰지 않는다
        self.demo = datetime.now().strftime("%Y-%m-%d %H:%M")  # 앱을 켠 시각이 시연 하나의 이름이다
        self.demo_runs = 0
        self.stage_s: dict[str, float] = {}

    # ---------- 경로·파일 ----------

    @property
    def calib_dir(self) -> Path:
        return self.root / "D9" / "calib" / ("" if self.real else "practice")

    def _robot(self):
        robot_io = pick_engine.load_robot_io(self.root)
        return robot_io, robot_io.load_limits(self.root / "D6" / "robot.json")

    def _stages(self, scene: int) -> list[tuple[str, Path, list[str], list[Path]]]:
        d8 = self.root / "D8"
        plan = [
            (name, (d8 / folder).resolve(), args, [(d8 / out).resolve() for out in outs])
            for name, folder, args, outs in self.run_all.stage_plan(self.real, scene)[:3]  # 4단계(모션)는 pick_engine이 한다
        ]
        return plan[1:] if self.reuse_scene and not self.real else plan

    # ---------- 점검 ----------

    def state(self, _body: dict) -> dict:
        return {
            "ok": True, "real": self.real, "busy": self.lock.locked(), "moved": self.moved, "reuse_scene": self.reuse_scene,
            "calib_pairs": len(calib.load_pairs(self.calib_dir)),
        }

    def check(self, _body: dict) -> dict:
        items = readiness.run_all(self.root, self.real, self.nooffset)
        failed = sum(r["status"] == "fail" for r in items)
        return {"ok": failed == 0, "items": items, "passed": sum(r["status"] == "ok" for r in items), "failed": failed, "total": len(items)}

    def progress(self, _body: dict) -> dict:
        return {"ok": True, "days": readiness.progress(self.root)}

    # ---------- 촬영 → 검출 → 좌표 → 경로 ----------

    def _wait_pose_problem(self) -> str:
        """실제 장비: 촬영 대기 자세(home_joints_deg)에서 벗어나 있으면 이유 한 줄. 상태 포트만 읽고 움직이지 않는다."""
        if not self.real:
            return ""
        robot_io, limits = self._robot()
        if limits.home_joints_deg is None:
            return "촬영 대기 자세가 저장되어 있지 않습니다. 보정 화면에서 「촬영 대기 자세 저장」을 먼저 하세요."
        _, joints = robot_io.read_now(True, limits)
        diff = max(abs(a - b) for a, b in zip(joints, limits.home_joints_deg))
        if diff <= robot_io.HOME_TOL_DEG:
            return ""
        return f"로봇이 촬영 대기 자세가 아닙니다(관절 차이 최대 {diff:.1f}°, 허용 {robot_io.HOME_TOL_DEG}°). 「촬영 대기 자세로 보내기」를 누르세요."

    def _run_stages(self, scene: int) -> tuple[list[dict], dict | None]:
        """촬영·검출·좌표변환을 D8 2_run_all.py의 run_stage로 돌린다. (단계 결과, 멈췄으면 그 결과)."""
        done: list[dict] = []
        for name, folder, args, outs in self._stages(scene):
            if name == "검출":
                self.target_path = outs[0]
            start = time.monotonic()
            reason = self.run_all.run_stage(folder, args, outs)
            done.append({"name": name, "ok": not reason, "reason": reason, "seconds": round(time.monotonic() - start, 1)})
            if reason:
                return done, done[-1]
        return done, None

    def _failed_checks(self) -> str:
        """준비 점검에서 실패한 항목 번호들. 없으면 빈 문자열."""
        return ", ".join(r["id"] for r in readiness.run_all(self.root, self.real, self.nooffset) if r["status"] == "fail")

    def prepare(self, body: dict) -> dict:
        failed = self._failed_checks()
        if failed:
            raise Reply(f"준비 점검을 통과하지 못한 항목이 있습니다: {failed}. 왼쪽 점검 목록에서 고칠 날을 확인하세요.")
        if body.get("new_scene"):
            self.reuse_scene, self.moved = False, 0
        problem = self._wait_pose_problem()
        if problem:
            return {"ok": False, "stage": "촬영 대기 자세", "reason": problem, "need_home": True, "stages": []}
        scene = body.get("scene") or 0
        if not isinstance(scene, int) or scene < 0:
            raise Reply("장면 번호는 0 이상의 정수여야 합니다.", 400)
        stages, stopped = self._run_stages(scene)
        self.stage_s = {s["name"]: s["seconds"] for s in stages}
        if stopped:
            finished = stopped["name"] == "검출" and "목표 물체(" in stopped["reason"] and "없습니다" in stopped["reason"]
            return {"ok": False, "done": finished, "moved": self.moved, "stage": stopped["name"], "reason": stopped["reason"], "stages": stages}
        p = pick_engine.plan(self.real, root=self.root, nooffset=self.nooffset)
        stages.append({"name": "경로", "ok": p["ok"], "reason": p["reason"], "seconds": 0.0})
        base = _read_json(self.root / "D6" / "base_target.json") or {}
        found = _read_json(self.target_path) if self.target_path else None
        return {**p, "stage": "" if p["ok"] else "경로", "stages": stages, "target": found, "base": base, "moved": self.moved}

    # ---------- 동작 ----------

    def execute(self, body: dict) -> dict:
        _confirmed(body)
        failed = self._failed_checks()
        if failed:  # 경로를 만든 뒤 설정 파일이 바뀌어 준비 점검이 실패가 됐다. 그 전에 만든 경로로는 움직이지 않는다
            pick_engine.discard()
            raise Reply(f"준비 점검을 통과하지 못한 항목이 있습니다: {failed}. 고친 뒤 경로를 다시 만드세요. 로봇은 움직이지 않았습니다.")
        out = pick_engine.execute(str(body.get("token") or ""), self.real, self.root)
        if self.log_demo and out["reason"] != pick_engine.MISMATCH:  # 확인 번호가 틀려 거절된 요청은 회가 아니다
            self._log_demo(out)
        if out["ok"]:
            self.moved += 1
            if not self.real:
                found = _read_json(self.target_path) if self.target_path else None
                if found:
                    erase_target(self.target_path.parent, found["u"], found["v"])
                    self.reuse_scene = True
        return {**out, "moved": self.moved}

    def _log_demo(self, out: dict) -> None:
        """「동작」 한 번을 demo_log.csv 한 줄로 남긴다. 열은 2_summarize_log.py, 3_mm_error.py, 5_failure_cases.py가 그대로 읽는 모양이다."""
        self.demo_runs += 1
        done, obj, spot = out["completed"], out.get("object") or {}, out["slot"]
        stages = [self.stage_s.get(s, 0.0) for s in self.run_all.STAGES[:3]]  # 촬영을 건너뛴 회(연습 장면 재사용)는 0
        row = [
            self.demo, self.demo_runs, datetime.now().strftime("%Y-%m-%d %H:%M:%S"), "실제 장비" if self.real else "연습", "",
            "완주" if done else f"4단계 {self.run_all.STAGES[3]}", "" if done else out["reason"], *stages, round(sum(out.get("legs_s") or []), 1) if done else "",
            "기본", *([obj["name"], f"{obj['x_mm']:.1f}", f"{obj['y_mm']:.1f}", f"({spot['x_mm']:.1f}, {spot['y_mm']:.1f})"] if done else [""] * 4),
        ]
        path = self.root / "D9" / "demo_log.csv"
        new = not path.exists()
        with path.open("a", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if new:
                w.writerow(["시연", "회", "시각", "모드", "장면", "결과", "멈춘 이유", *(f"{s}_s" for s in self.run_all.STAGES), "변형", "물체", "물체_X_mm", "물체_Y_mm", "놓을 곳"])
            w.writerow(row)

    def go_home(self, body: dict) -> dict:
        _confirmed(body)
        robot_io, limits = self._robot()
        robot = robot_io.connect(self.real, limits)
        try:
            robot_io.move_home(robot, limits)
        except robot_io.SafetyError as e:
            raise Reply(f"촬영 대기 자세로 가지 못했습니다: {e}") from None
        finally:
            robot.close()
        return {"ok": True, "reason": "촬영 대기 자세에 도착했습니다."}

    def reset_slots(self, _body: dict) -> dict:
        pick_engine.reset_slots(self.root)
        return {"ok": True, "reason": "놓을 곳 칸을 모두 비웠습니다. 실제 놓을 곳의 물체도 치우세요."}

    def save_home(self, body: dict) -> dict:
        """지금 자세를 촬영 대기 자세로 ../D6/robot.json에 저장한다. 다른 필드는 그대로 둔다."""
        if body.get("confirm") is not True:
            raise Reply("저장 확인이 빠졌습니다. 아무것도 저장하지 않았습니다.")
        if (_read_json(self.root / "D6" / "T_base_cam.json") or {}).get("setup") == "eye_in_hand":
            raise Reply("손목 카메라는 T_base_cam.json을 홈 포즈로 계산합니다. 여기서 홈 포즈만 바꾸면 물체 위치가 틀려지므로 저장하지 않았습니다. 로봇을 새 자세에 두고 code/D6에서 python 1_save_home.py real을 실행하세요.")
        robot_io, limits = self._robot()
        pose, joints = robot_io.read_now(self.real, limits)
        path = self.root / "D6" / "robot.json"
        data = json.loads(path.read_text(encoding="utf-8"))
        data["home_joints_deg"] = [round(a, 3) for a in joints]
        data["home_tool_pose"] = [round(a, 2) for a in (pose.x_mm, pose.y_mm, pose.z_mm, *pose.rotation_deg)]
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        return {"ok": True, "reason": "촬영 대기 자세를 robot.json에 저장했습니다.", "joints_deg": data["home_joints_deg"], "tool_pose": data["home_tool_pose"]}

    # ---------- 장비 테스트 (사람이 누를 때만) ----------

    def test_robot(self, _body: dict) -> dict:
        robot_io, limits = self._robot()
        pose, joints = robot_io.read_now(self.real, limits)
        return {"ok": True, "reason": "로봇 상태를 읽었습니다. 로봇은 움직이지 않았습니다.", "tool_pose": [pose.x_mm, pose.y_mm, pose.z_mm, *pose.rotation_deg], "joints_deg": list(joints)}

    def test_camera(self, _body: dict) -> dict:
        _, folder, args, outs = self.run_all.stage_plan(self.real, 0)[0]
        folder, outs = (self.root / "D8" / folder).resolve(), [(self.root / "D8" / o).resolve() for o in outs]
        reason = self.run_all.run_stage(folder, args, outs)
        self.reuse_scene = False  # 연습 장면을 새로 만들었으니 지운 장면은 사라졌다
        return {"ok": not reason, "reason": reason or "사진을 한 장 찍었습니다."}

    def test_gripper(self, body: dict) -> dict:
        _confirmed(body)
        robot_io, limits = self._robot()
        robot = robot_io.connect(self.real, limits)
        gripper = None
        try:
            gripper = pick_engine.connect_gripper(self.real, limits, robot, self.root)
            wait_s = pick_engine.gripper_wait_s(self.root)  # 다 여닫히기 전에 반대 명령을 주지 않는다
            for step in (gripper.release, gripper.grip, gripper.release):
                step()
                time.sleep(wait_s)
        finally:
            if gripper is not None:
                gripper.disconnect()
            robot.close()
        return {"ok": True, "reason": "그리퍼를 열고 닫고 다시 열었습니다. 완료 신호(DI)는 아직 읽지 않습니다 — 눈으로 확인하세요."}

    # ---------- 보정 (eye-to-hand) ----------

    def calib_status(self, _body: dict) -> dict:
        pairs = calib.load_pairs(self.calib_dir)
        try:
            board, board_error = calib.load_board(self.root / "D9" / "calib_board.json"), ""
        except ValueError as e:
            board, board_error = None, str(e)
        return {
            "ok": True, "practice": not self.real, "board": board, "board_error": board_error, "pairs": [p["name"] for p in pairs],
            "min_pairs": calib.MIN_PAIRS, "warnings": calib.rotation_warnings(pairs) if len(pairs) > 1 else [],
            "saved": _read_json(self.root / "D6" / "T_base_cam.json"),
        }

    def calib_board(self, body: dict) -> dict:
        board = {"type": "chessboard", "cols": body.get("cols"), "rows": body.get("rows"), "square_mm": body.get("square_mm")}
        path = self.root / "D9" / "calib_board.json"
        tmp = path.with_suffix(".tmp")
        tmp.write_text(json.dumps(board, indent=2), encoding="utf-8")
        try:
            calib.load_board(tmp)
        except ValueError as e:
            tmp.unlink()
            raise Reply(str(e).replace(tmp.name, "보드 값")) from None
        tmp.replace(path)
        return {"ok": True, "reason": "보드 값을 저장했습니다.", "board": board}

    def _practice_pair(self) -> tuple[list[float], np.ndarray, np.ndarray]:
        """모사 자세 한 쌍과 그 자세로 그린 보드 사진. 번호는 지금까지 찍은 수 + 뺀 수라 뺀 쌍이 다시 나오지 않는다."""
        k = len(calib.load_pairs(self.calib_dir)) + len(list((self.calib_dir / "removed").glob("*pair_*.json")))
        pair = calib.synthetic_pairs(PRACTICE_T_BASE_CAM, PRACTICE_T_FLANGE_BOARD, k + 1, noise_mm=0.5, noise_deg=0.2, seed=0)[k]
        try:
            board = calib.load_board(self.root / "D9" / "calib_board.json")
        except ValueError:
            board = PRACTICE_BOARD
        return pair["flange_pose"], pair["T_cam_board"], board_photo(pair["T_cam_board"], board)

    def _real_pair(self) -> tuple[list[float], np.ndarray, np.ndarray]:
        """카메라로 한 장 찍어 보드를 찾고, 로봇 브리지에서 플랜지 자세를 읽는다. 로봇은 움직이지 않는다."""
        board = calib.load_board(self.root / "D9" / "calib_board.json")
        k = _read_json(self.root / "D6" / "intrinsics.json") or {}
        if not all(isinstance(k.get(key), (int, float)) for key in ("fx", "fy", "cx", "cy")):
            raise Reply("D6/intrinsics.json의 fx, fy, cx, cy가 없습니다. D6 실습 1 `1_save_intrinsics.py`를 먼저 하세요.")
        shot = self.test_camera({})
        if not shot["ok"]:
            raise Reply(f"촬영 실패: {shot['reason']}")
        color = cv2.imread(str(self.root / "D5" / "captures" / "scene_color.png"))
        matrix = np.array([[k["fx"], 0, k["cx"]], [0, k["fy"], k["cy"]], [0, 0, 1.0]])
        t_cam_board = calib.find_board(cv2.cvtColor(color, cv2.COLOR_BGR2GRAY), board, matrix)
        if t_cam_board is None:
            raise Reply("보드 못 찾음: 사진에서 보드를 찾지 못해 이 자세는 저장하지 않았습니다. 보드가 사진 안에 다 들어오고 반사가 없게 자세를 바꾸세요.")
        draw_board_axes(color, t_cam_board, matrix, board["square_mm"])
        robot_io, limits = self._robot()
        robot = robot_io.connect(True, limits)
        try:
            flange = robot.flange_pose()
        finally:
            robot.close()
        return [flange.x_mm, flange.y_mm, flange.z_mm, *flange.rotation_deg], t_cam_board, color

    def calib_shot(self, _body: dict) -> dict:
        flange, t_cam_board, image = self._real_pair() if self.real else self._practice_pair()
        name = calib.save_pair(flange, t_cam_board, image, self.calib_dir)
        self.calib_result = None
        pairs = calib.load_pairs(self.calib_dir)
        return {"ok": True, "reason": f"{name}을 저장했습니다. 지금 {len(pairs)}쌍입니다.", "pairs": [p["name"] for p in pairs], "warnings": calib.rotation_warnings(pairs)}

    def calib_remove(self, body: dict) -> dict:
        """쌍 하나를 calib/removed/로 옮긴다(지우지 않는다). 흩어짐이 큰 쌍을 빼고 다시 계산할 때."""
        name = body.get("name")
        if not (isinstance(name, str) and PAIR_NAME.fullmatch(name) and (self.calib_dir / f"{name}.json").exists()):
            raise Reply("뺄 쌍 이름이 없습니다. 화면을 새로 고친 뒤 다시 누르세요.")
        removed = self.calib_dir / "removed"
        removed.mkdir(exist_ok=True)
        for path in self.calib_dir.glob(f"{name}.*"):
            path.replace(removed / f"{datetime.now():%Y%m%d_%H%M%S}_{path.name}")
        self.calib_result = None
        pairs = calib.load_pairs(self.calib_dir)
        return {"ok": True, "reason": f"{name}을 뺐습니다(calib/removed/에 남김). 「계산」을 다시 누르세요.", "pairs": [p["name"] for p in pairs], "warnings": calib.rotation_warnings(pairs)}

    def calib_solve(self, _body: dict) -> dict:
        pairs = calib.load_pairs(self.calib_dir)
        try:
            self.calib_result = {**calib.solve(pairs), "n": len(pairs)}
        except ValueError as e:
            raise Reply(str(e)) from None
        r = self.calib_result
        return {
            "ok": True, "err_mm": round(r["err_mm"], 2), "err_deg": round(r["err_deg"], 2), "n": r["n"],
            "per_pair": [{**q, "mm": round(q["mm"], 2), "deg": round(q["deg"], 2)} for q in r["per_pair"]],
            "T_base_cam": np.round(r["T_base_cam"], 3).tolist(), "warnings": calib.rotation_warnings(pairs),
        }

    def calib_save(self, body: dict) -> dict:
        if not self.real:
            raise Reply("연습 모드의 보정은 모사 자세라 저장하지 않습니다. 실제 장비 모드(python 9_app.py real)에서 보정하세요.")
        if self.calib_result is None:
            raise Reply("「계산」을 먼저 누르세요. 저장하지 않았습니다.")
        if body.get("confirm") is not True:
            raise Reply("저장 확인이 빠졌습니다. 아무것도 저장하지 않았습니다.")
        path = calib.save_result(self.calib_result, self.root / "D6", self.calib_result["n"])
        return {"ok": True, "reason": f"{path.name}을 저장했습니다. 이전 파일은 날짜를 붙여 남겼습니다."}

    def calib_clear(self, _body: dict) -> dict:
        """찍은 쌍을 지우지 않고 calib_old_<날짜시각> 폴더로 옮긴다."""
        folder = self.calib_dir
        if folder.exists() and any(folder.glob("pair_*.json")):
            folder.rename(folder.with_name(f"{folder.name or 'calib'}_old_{datetime.now():%Y%m%d_%H%M%S}"))
        self.calib_result = None
        return {"ok": True, "reason": "찍은 쌍을 옆 폴더로 옮겼습니다. 처음부터 다시 찍으세요.", "pairs": []}

    # ---------- 놓을 곳 격자 ----------

    def grid_status(self, _body: dict) -> dict:
        grids = _read_json(self.root / "D9" / "place_grid.json") or {}
        return {"ok": True, **readiness.grid_layout(self.root, grids), "practice_file": grids.get("practice") is True, "used": pick_engine.read_used(self.root)}

    def grid_save(self, body: dict) -> dict:
        """화면의 칸 수·간격을 place_grid.json에 쓴다. 한 칸이라도 작업 범위 밖이면 쓰지 않는다. 실제 장비 모드에서 쓰면 practice: false."""
        by_class = body.get("by_class")
        if not (isinstance(by_class, dict) and by_class):
            raise Reply("격자 값이 비어 있습니다. 저장하지 않았습니다.")
        for name, grid in by_class.items():
            if not (isinstance(grid, dict) and all(type(grid.get(k)) is int and 1 <= grid[k] <= GRID_MAX for k in ("nx", "ny"))):
                raise Reply(f"{name}: 칸 수는 1~{GRID_MAX}의 정수여야 합니다. 저장하지 않았습니다.")
        path = self.root / "D9" / "place_grid.json"
        old = _read_json(path) or {}
        new = {"practice": not self.real, "by_class": {n: {k: g.get(k) for k in ("nx", "ny", "dx_mm", "dy_mm")} for n, g in by_class.items()}}
        if old.get("default"):
            new["default"] = old["default"]
        layout = readiness.grid_layout(self.root, new)
        problem = layout["problem"] or next((c["problem"] for c in layout["classes"] if c["problem"]), "")
        if problem:
            raise Reply(f"{problem} 저장하지 않았습니다.")
        path.write_text(json.dumps(new, ensure_ascii=False, indent=2), encoding="utf-8")
        used = pick_engine.read_used(self.root)
        note = " 쓴 칸 기록이 남아 있습니다. 칸 번호가 바뀌었으면 「칸 비우기」를 누르세요." if any(used.values()) else ""
        return {"ok": True, "reason": f"place_grid.json에 저장했습니다.{note}", **layout, "used": used}

    # ---------- 디지털 트윈 ----------

    def twin(self, _body: dict) -> dict:
        """작업 범위, 로봇(촬영 대기 자세)과 그리퍼, 카메라와 찍은 사진, 물체, 경로, 놓을 곳 칸을 베이스 좌표(mm)로. 파일만 읽고 로봇에 접속하지 않는다."""
        to_base = _load(self.root / "D6" / "2_to_base.py", "to_base_twin")
        _, limits = self._robot()
        notes, camera, objects = [], None, []
        d5 = self.root / "D5" if self.real else self.root / "D5" / "captures" / "sample"
        target = _read_json(self.target_path or d5 / "target.json")
        try:
            t, _ = to_base.load_extrinsic(self.root / "D6" / "T_base_cam.json")
            k = to_base.load_intrinsics(self.root / "D6" / "intrinsics.json")
            camera = {
                "position": [round(float(a), 1) + 0.0 for a in t[:3, 3]], "look": [round(float(a), 4) + 0.0 for a in t[:3, 2]],
                "up": [round(float(-a), 4) + 0.0 for a in t[:3, 1]], "fov_deg": round(math.degrees(2 * math.atan(k["cy"] / k["fy"])), 1),
                "aspect": round(k["cx"] / k["cy"], 3),
                "on_wrist": (_read_json(self.root / "D6" / "T_base_cam.json") or {}).get("setup") == "eye_in_hand",  # 손목 카메라는 로봇과 함께 움직인다
            }
            objects = twin_objects(d5 / "objects.csv", k, t, (target["u"], target["v"]) if target else None)
            names = readiness._class_names(self.root) or {}  # objects.csv의 class는 번호다. torch가 없으면 번호 그대로
            for o in objects:
                o["class"] = names.get(int(o["class"]), o["class"]) if o["class"].isdigit() else o["class"]
        except SystemExit as e:
            notes.append(f"카메라·물체를 그리지 못했습니다: {e}")
        if not objects:
            notes.append("검출한 물체가 없습니다. 「집어 옮기기」에서 「촬영하고 경로 만들기」를 먼저 누르세요.")
        poses = pick_engine._latest.get("path", [])
        path = [{"name": name, "x_mm": p.x_mm, "y_mm": p.y_mm, "z_mm": p.z_mm} for name, p, _ in poses]
        h = limits.home_pose
        home_joints, path_joints = self._twin_joints(limits, [p for _, p, _ in poses], notes)
        try:
            gripper, why = pick_engine.gripper_shape(self.root, self.real, limits)
        except SystemExit as e:
            gripper, why = None, f"그리퍼를 그리지 못했습니다: {e}"
        if why:
            notes.append(why)
        photo = next((name for name in ("target", "scene") if self.image_path(name).exists()), None)  # 검출 결과 사진이 없으면 찍은 사진 그대로
        return {
            "ok": True, "real": self.real, "box": [list(axis) for axis in limits.workspace_mm],
            "home": None if h is None else [h.x_mm, h.y_mm, h.z_mm, *h.rotation_deg], "home_joints": home_joints, "path_joints": path_joints,
            "camera": camera, "photo": photo, "gripper": gripper, "objects": objects, "base_target": _read_json(self.root / "D6" / "base_target.json"),
            "photo_fill": photo_fill(self.image_path(photo), self.image_path("mask")) if photo else None,
            "path": path, "slot": pick_engine._latest.get("slot"), "grid": self.grid_status({}), "notes": notes,
            "grip_at": pick_engine.GRIP_AT, "release_at": pick_engine.RELEASE_AT,  # 경로 재생 때 집고 놓는 경유점 번호
        }

    def _twin_joints(self, limits, poses: list, notes: list[str]) -> tuple[list | None, list]:
        """화면 속 HCR-3A(D3 robot_view.py)의 관절값: 촬영 대기 자세, 경유점마다. 그릴 수 없으면 None·[]와 이유 한 줄."""
        home, joints, why = pick_engine.reach(self.root, self.real, limits, poses)
        if home is None:
            notes.append(why or "화면 속 로봇을 촬영 대기 자세로 놓지 못했습니다(자세가 없거나 팔이 닿지 않음).")
            return None, []
        if why:
            notes.append(f"화면 속 {why}. 움직임은 경유점 {len(joints)}까지만 보여 줍니다.")
        return home, joints

    def twin_robot(self, _body: dict) -> dict:
        """화면 속 HCR-3A 모양(D3 robot_model/hcr3a.npz): DH 표와 링크 7개의 꼭짓점·삼각형(링크 좌표, mm). 화면이 처음 한 번 받는다."""
        path = self.root / "D3" / "robot_model" / "hcr3a.npz"
        if not path.exists():
            raise Reply("D3/robot_model/hcr3a.npz가 없습니다. 강사에게 D3 폴더를 다시 받으세요.")
        data = np.load(path)
        links = [{"v": data[f"v{i}"].round(1).ravel().tolist(), "f": data[f"f{i}"].ravel().tolist()} for i in range(7)]
        return {"ok": True, "dh": data["dh"].tolist(), "links": links}

    # ---------- 그림 ----------

    def image_path(self, name: str) -> Path | None:
        if PAIR_NAME.fullmatch(name):
            return self.calib_dir / f"{name}.png"
        sample = "" if self.real else "sample"
        folder = self.root / "D5" / "captures" / sample
        files = {"target": folder / "target.png", "scene": folder / "scene_color.png", "mask": folder / "target_mask.png"}
        return files.get(name)


GET_ROUTES = {
    "/api/state": App.state, "/api/readiness": App.check, "/api/progress": App.progress, "/api/calib": App.calib_status, "/api/grid": App.grid_status,
    "/api/twin": App.twin, "/api/twin/robot": App.twin_robot,
}
POST_ROUTES = {
    "/api/prepare": App.prepare, "/api/execute": App.execute, "/api/home/go": App.go_home, "/api/home/save": App.save_home,
    "/api/slots/reset": App.reset_slots, "/api/test/robot": App.test_robot, "/api/test/camera": App.test_camera,
    "/api/test/gripper": App.test_gripper, "/api/calib/board": App.calib_board, "/api/calib/shot": App.calib_shot,
    "/api/calib/solve": App.calib_solve, "/api/calib/save": App.calib_save, "/api/calib/clear": App.calib_clear,
    "/api/calib/remove": App.calib_remove, "/api/grid/save": App.grid_save,
}


class Handler(SimpleHTTPRequestHandler):
    """정적 파일(app/)과 /api/. 다른 사이트에서 보낸 요청(로봇을 움직일 수 있다)은 Host·Origin·Content-Type으로 막는다."""

    app: App
    extensions_map: ClassVar[dict[str, str]] = {**SimpleHTTPRequestHandler.extensions_map, ".js": "text/javascript"}  # Windows 레지스트리가 .js를 text/plain으로 주면 모듈 스크립트가 안 열린다

    def __init__(self, *args, **kwargs) -> None:
        super().__init__(*args, directory=str(APP_DIR), **kwargs)

    def log_message(self, format: str, *args) -> None:  # 요청마다 찍는 줄은 터미널을 덮는다
        return

    def _send(self, status: int, data: dict) -> None:
        body = json.dumps(data, ensure_ascii=False).encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(body)))
        self.end_headers()
        self.wfile.write(body)

    def _local_host(self) -> bool:
        port = self.server.server_address[1]
        return self.headers.get("Host", "") in (f"{HOST}:{port}", f"localhost:{port}")

    def _same_origin(self) -> bool:
        origin = self.headers.get("Origin")
        return origin is None or origin == f"http://{self.headers.get('Host', '')}"

    def _call(self, func, body: dict, locked: bool) -> None:
        if locked and not self.app.lock.acquire(blocking=False):
            self._send(409, {"ok": False, "reason": BUSY})
            return
        reply = None
        try:
            reply = (200, func(self.app, body))
        except Reply as e:
            reply = (e.status, {"ok": False, "reason": e.reason})
        except SystemExit as e:  # D6~D8 함수는 학생에게 보일 안내를 SystemExit으로 낸다
            reply = (200, {"ok": False, "reason": str(e)})
        finally:
            if locked:
                self.app.lock.release()
            if reply is None:  # 예상 못 한 오류: 화면이 멈추지 않게 원문을 「자세히」로 답하고, 오류는 터미널에도 그대로 찍힌다
                error = sys.exc_info()[1]
                reply = (500, {"ok": False, "reason": f"앱 오류가 났습니다. 강사에게 알려 주세요: {error}", "detail": traceback.format_exc()})
            self._send(*reply)

    def do_GET(self) -> None:
        if not self._local_host():
            self._send(403, {"ok": False, "reason": "이 컴퓨터의 주소(127.0.0.1)로만 열 수 있습니다."})
            return
        path = urlparse(self.path).path
        if path in GET_ROUTES:
            self._call(GET_ROUTES[path], {}, locked=False)
        elif path.startswith("/api/image/"):
            self._image(path.rsplit("/", 1)[-1])
        elif path.startswith("/api/"):
            self._send(404, {"ok": False, "reason": "없는 주소입니다."})
        else:
            super().do_GET()

    def _image(self, name: str) -> None:
        path = self.app.image_path(name)
        if path is None or not path.exists():
            self._send(404, {"ok": False, "reason": "그림이 아직 없습니다."})
            return
        data = path.read_bytes()
        self.send_response(200)
        self.send_header("Content-Type", "image/png")
        self.send_header("Cache-Control", "no-store")
        self.send_header("Content-Length", str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def _body(self) -> dict | None:
        length = int(self.headers.get("Content-Length") or 0)
        if length > BODY_MAX:
            return None
        try:
            data = json.loads(self.rfile.read(length) or b"{}")
        except ValueError:
            return None
        return data if isinstance(data, dict) else None

    def do_POST(self) -> None:
        json_type = self.headers.get("Content-Type", "").split(";")[0].strip() == "application/json"
        if not (self._local_host() and self._same_origin() and json_type):
            self._send(403, {"ok": False, "reason": "이 앱 화면에서 보낸 요청만 받습니다."})
            return
        func = POST_ROUTES.get(urlparse(self.path).path)
        if func is None:
            self._send(404, {"ok": False, "reason": "없는 주소입니다."})
            return
        body = self._body()
        if body is None:
            self._send(400, {"ok": False, "reason": "요청 내용이 JSON 객체가 아닙니다."})
            return
        self._call(func, body, locked=True)


def make_server(app: App, port: int = PORT) -> ThreadingHTTPServer:
    handler = type("BoundHandler", (Handler,), {"app": app})
    return ThreadingHTTPServer((HOST, port), handler)


def main() -> None:
    args = sys.argv[1:]
    real, nooffset = "real" in args, "nooffset" in args
    port = int(args[args.index("--port") + 1]) if "--port" in args else PORT
    if hasattr(sys.stdout, "reconfigure"):
        sys.stdout.reconfigure(encoding="utf-8")
    server = make_server(App(ROOT, real, nooffset), port)
    url = f"http://{HOST}:{server.server_address[1]}/"
    print(f"D9 시연 앱 — {'실제 장비' if real else '연습'} 모드{', D6 보정 없음(nooffset)' if nooffset else ''}: {url}  (끝내려면 이 창에서 Ctrl+C)")
    if "--no-browser" not in args:
        webbrowser.open(url)
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("앱을 끝냈습니다.")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
