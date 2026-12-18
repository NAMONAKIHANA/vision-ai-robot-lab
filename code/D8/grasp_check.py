"""D8 — 집기 전 검사. 그리퍼(JEGK, 턱 3개)가 내려가기 전에 세 턱이 내려갈 자리가 비었는지 D5 장면 depth로 본다.

  check(...)   걸리면 SystemExit으로 멈추고, 통과하면 화면에 낼 한 줄을 돌려준다
- 턱 자리: 물체 가운데에서 턱 방향으로 (다 벌린 안쪽 지름 ÷ 2)부터 턱 두께만큼, 턱 방향에 직각으로 턱 폭만큼인 네모
- 턱 자리에 집는 높이(턱 끝 Z)보다 높은 점이 있으면 걸린다. 그 점이 목표 물체 마스크 안이면 물체가 벌어지는 폭보다 넓은 것이고, 밖이면 옆에 다른 것이 있는 것이다
- 턱 자리에 잰 depth가 하나도 없으면(그림자, 사진 밖) 비었는지 모르므로 멈춘다
- 물체 가운데는 D6 base_target.json의 x_mm, y_mm(offset.json 보정 전)을 쓴다. 사진 속 점들과 같은 좌표라야 하기 때문이다
- 픽셀 → 카메라 좌표 → 베이스 좌표 식은 D6 2_to_base.py와 같다. 그 파일은 불러올 때 명령줄 인자를 읽어서 여기에 식을 따로 둔다
- 보지 않는 것: 위치 오차, 턱이 닫히며 지나가는 길의 옆 물체, 팔과 손목이 닿는 곳
실행: 단독 실행 없음. 1_pick_place.py real과 D9 시연 앱(pick_engine.py)이 부른다
읽는 파일(code_dir 기준): D5/target.json과 그 안의 depth·mask 경로, D6/intrinsics.json, D6/T_base_cam.json
"""

import json
import math
from pathlib import Path

import cv2
import numpy as np

JAW_COUNT = 3  # JEGK의 턱 수. 턱 사이 각도는 360° ÷ JAW_COUNT


def _read_json(path: Path, how: str) -> dict:
    if not path.exists():
        raise SystemExit(f"집기 전 검사: {path.as_posix()}이 없습니다. {how}")
    return json.loads(path.read_text(encoding="utf-8"))


def _read_image(path: Path) -> np.ndarray:
    if not path.exists():
        raise SystemExit(f"집기 전 검사: {path.as_posix()}이 없습니다. code/D5에서 python 1_capture_scene.py와 python 2_pick_target.py를 다시 실행하세요.")
    return cv2.imdecode(np.fromfile(path, np.uint8), cv2.IMREAD_UNCHANGED)  # cv2.imread는 한글이 든 경로를 못 읽는다


def scene_points(code_dir: Path) -> tuple[np.ndarray, np.ndarray]:
    """D5 장면 depth에서 잰 픽셀을 모두 베이스 좌표 점(3×N, mm)으로 바꾼다. 둘째 값은 점마다 목표 물체 마스크 안인가(N개)."""
    d5, d6 = code_dir / "D5", code_dir / "D6"
    target = _read_json(d5 / "target.json", "code/D5에서 python 2_pick_target.py를 다시 실행하세요.")
    k = _read_json(d6 / "intrinsics.json", "code/D6에서 python 1_save_intrinsics.py를 실행하세요.")
    t = np.array(_read_json(d6 / "T_base_cam.json", "code/D6에서 python 1_save_home.py real을 실행하세요.").get("T_base_cam"), dtype=float)
    if "depth" not in target or "mask" not in target or t.shape != (4, 4) or any(key not in k for key in ("fx", "fy", "cx", "cy")):
        raise SystemExit("집기 전 검사: D5 target.json의 depth·mask 경로, D6 intrinsics.json의 fx·fy·cx·cy, D6 T_base_cam.json의 4×4 행렬 중 빠진 것이 있습니다. D5 2_pick_target.py와 D6 1_save_home.py real을 다시 실행하세요.")
    depth = _read_image(d5 / target["depth"])
    mask = _read_image(d5 / target["mask"]) > 0
    v, u = np.nonzero(np.isfinite(depth) & (depth > 0))  # 빈 픽셀(NaN, 0)은 뺀다
    z = depth[v, u].astype(float)
    cam = np.stack([(u - k["cx"]) * z / k["fx"], (v - k["cy"]) * z / k["fy"], z, np.ones_like(z)])
    return (t @ cam)[:3], mask[v, u]


def blocked_jaws(points: np.ndarray, in_target: np.ndarray, x_mm: float, y_mm: float, grip_z_mm: float, jaw0_deg: float, open_d: float, thick: float, width: float) -> list[str]:
    """턱마다 턱 자리를 보고, 걸리거나 확인하지 못한 턱의 설명을 모아 돌려준다(모두 비었으면 빈 목록). jaw0_deg는 첫 턱이 베이스 XY에서 향하는 각도다."""
    dx, dy = points[0] - x_mm, points[1] - y_mm
    found = []
    for n in range(JAW_COUNT):
        deg = jaw0_deg + n * 360.0 / JAW_COUNT
        c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
        along, across = dx * c + dy * s, dy * c - dx * s  # 턱 방향 거리, 턱 방향에 직각인 거리
        spot = (along >= open_d / 2) & (along <= open_d / 2 + thick) & (np.abs(across) <= width / 2)
        name = f"턱 {n + 1}({(deg + 180.0) % 360.0 - 180.0:.0f}° 방향)"
        if not spot.any():
            found.append(f"{name} 자리에 잰 depth가 없어 비었는지 확인하지 못했습니다(그림자이거나 사진 밖)")
            continue
        high = spot & (points[2] > grip_z_mm)
        if high.any():
            wide = in_target[high].mean() > 0.5  # 걸린 점의 반 넘게가 목표 물체 마스크 안이면 물체 자신이 걸린 것
            what = f"물체가 그리퍼가 벌어지는 폭 {open_d:g} mm보다 넓습니다" if wide else "옆에 다른 것이 있습니다"
            found.append(f"{name} 자리에 Z {points[2][high].max():.1f} mm인 점이 있습니다. {what}")
    return found


def check(code_dir: Path, x_mm: float, y_mm: float, grip_z_mm: float, jaw0_deg: float, open_d: float | None, thick: float | None, width: float | None) -> str:
    """세 턱 자리가 비었으면 화면에 낼 한 줄을 돌려주고, 아니면 SystemExit. open_d, thick, width는 gripper_io.py의 JAW_OPEN_DIAMETER_MM, JAW_THICK_MM, JAW_WIDTH_MM이다."""
    if open_d is None or thick is None or width is None:
        raise SystemExit("집기 전 검사: gripper_io.py의 JAW_OPEN_DIAMETER_MM, JAW_THICK_MM, JAW_WIDTH_MM 중 빈 값이 있습니다. 그리퍼 턱을 재서 넣으세요.")
    points, in_target = scene_points(code_dir)
    found = blocked_jaws(points, in_target, x_mm, y_mm, grip_z_mm, jaw0_deg, open_d, thick, width)
    if found:
        raise SystemExit("집기 전 검사: " + " / ".join(found) + ". 아무 경유점으로도 움직이지 않았습니다. 넓은 물체는 이 그리퍼로 집지 못합니다. 옆 물체는 치우고 D5 촬영부터 다시 하세요.")
    return f"집기 전 검사 통과: 세 턱이 내려갈 자리(가운데에서 {open_d / 2:.1f}~{open_d / 2 + thick:.1f} mm)에 집는 높이 Z {grip_z_mm:.1f} mm보다 높은 것이 없습니다."
