"""D6 실습 2, 3 — 일부러 틀린 값을 넣고 어느 단계에서 멈추는지, 멈추지 않으면 베이스 좌표가 몇 mm 틀어지는지 본다.

실행: python 4_fault_inject.py        고장 8가지 × 사진 속 자리 5곳 (로봇 안 씀)
      python 4_fault_inject.py move   고장마다 우리 조 target.json 물체 위로 연습 로봇 이동을 시도 (실습실 로봇은 안 씀)
      python 4_fault_inject.py move sample   같은 일을 D5 연습 장면 target.json(captures/sample)으로
필요: intrinsics.json, T_tool_cam.json, robot.json(홈 포즈가 들어 있는 것), 2_to_base.py의 빈칸 2곳을 채운 상태
조 파일은 고치지 않는다. 틀린 값은 임시 폴더에만 쓴다. 멈추는 곳은 실제 코드(load_intrinsics, load_tool_cam, load_extrinsic, check_pose)가 정한다.
"""

import importlib
import json
import math
import sys
import tempfile
from pathlib import Path

import numpy as np

import robot_io

to_base = importlib.import_module("2_to_base")
home = importlib.import_module("1_save_home")

CLEARANCE_MM = 100.0  # 3_move_above.py와 같은 띄우는 높이
SPEED_MM_S = 20.0
OBJECT_TOP_Z_MM = 25.0  # 사진 속 자리의 물체 윗면 높이로 가정하는 베이스 Z (mm). 카메라 → 물체 거리(Z)를 이 값으로 정한다
EDGE = 0.55  # 가장자리 자리는 사진 가운데에서 가로 cx, 세로 cy의 이 비율만큼 떨어진 곳이다
SCENE_NAMES = ("가운데", "왼쪽 위", "오른쪽 위", "왼쪽 아래", "오른쪽 아래")


def rot_x(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    t = np.eye(4)
    t[1, 1], t[1, 2], t[2, 1], t[2, 2] = c, -s, s, c
    return t


def rot_z(deg: float) -> np.ndarray:
    c, s = math.cos(math.radians(deg)), math.sin(math.radians(deg))
    t = np.eye(4)
    t[0, 0], t[0, 1], t[1, 0], t[1, 1] = c, -s, s, c
    return t


def with_shift(t: np.ndarray, dx: float) -> np.ndarray:
    out = t.copy()
    out[0, 3] += dx
    return out


def with_cell(t: np.ndarray, row: int, col: int, value: float) -> np.ndarray:
    out = t.copy()
    out[row, col] = value
    return out


# (이름, 함수(내부 파라미터 k, T_tool_cam) → 틀린 (k, T_tool_cam))
FAULTS = [
    # TODO(빈칸): fx를 실제보다 10% 크게 넣는다. k["fx"] * 1.1
    ("fx를 10% 크게", lambda k, t: ({**k, "fx": ____}, t)),
    ("T_tool_cam 보는 축 둘레 3° 틀림", lambda k, t: (k, t @ rot_z(3.0))),
    ("fx가 0 (빈 값)", lambda k, t: ({**k, "fx": 0}, t)),
    ("T_tool_cam 이동 성분이 m 단위", lambda k, t: (k, with_cell(with_cell(with_cell(t, 0, 3, t[0, 3] / 1000), 1, 3, t[1, 3] / 1000), 2, 3, t[2, 3] / 1000))),
    ("T_tool_cam 숫자 한 칸을 잘못 옮김", lambda k, t: (k, with_cell(t, 0, 1, -0.9))),
    ("T_tool_cam 이동 성분 X가 5 mm 틀림", lambda k, t: (k, with_shift(t, 5.0))),
    ("T_tool_cam 방향 1° 틀림", lambda k, t: (k, t @ rot_x(1.0))),
    ("T_tool_cam 행렬 방향이 반대", lambda k, t: (k, np.linalg.inv(t))),
]


def shift_mm(p_bad: np.ndarray, p_good: np.ndarray) -> float:
    """틀린 값으로 구한 베이스 X, Y와 맞는 값의 거리 (mm)."""
    # TODO(빈칸): 두 점의 앞 두 값(X, Y) 차이의 길이. np.linalg.norm에 (p_bad − p_good)[:2]를 넣는다.
    # np.linalg.norm(a)는 배열 a의 길이 √(a₀² + a₁² + …)를 돌려준다. 예: np.linalg.norm(np.array([3.0, 4.0]))는 5.0이다. 배열 a의 앞 n개는 a[:n]이다.
    return ____


def stop_reason(call) -> str | None:
    """call()을 실행해 멈춤(SystemExit, SafetyError)이면 그 메시지의 첫 문장을, 통과하면 None을 돌려준다."""
    try:
        call()
    except SystemExit as e:
        return str(e).split(". ")[0].rstrip(".")
    except robot_io.SafetyError as e:
        return f"안전 검사: {e}".split(". ")[0].rstrip(".")
    return None


def load_chain(k: dict, t_tool_cam: np.ndarray, home_pose: robot_io.Pose, tmp: Path) -> tuple[dict, np.ndarray, str | None]:
    """틀린 값을 임시 파일로 쓰고 실제 로더 3개에 통과시킨다. (k, T_base_cam, 멈춘 곳)."""
    (tmp / "intrinsics.json").write_text(json.dumps(k), encoding="utf-8")
    (tmp / "T_tool_cam.json").write_text(json.dumps({"practice": True, "T_tool_cam": t_tool_cam.tolist()}), encoding="utf-8")
    why = stop_reason(lambda: to_base.load_intrinsics(tmp / "intrinsics.json"))
    if why:
        return k, np.eye(4), f"내부 파라미터 검사: {why}"
    home.TOOL_CAM_PATH = tmp / "T_tool_cam.json"
    why = stop_reason(home.load_tool_cam)
    if why:
        return k, np.eye(4), f"T_tool_cam 검사: {why}"
    t_base_cam = home.pose_matrix(home_pose) @ t_tool_cam
    (tmp / "T_base_cam.json").write_text(json.dumps({"practice": True, "T_base_cam": t_base_cam.tolist()}), encoding="utf-8")
    to_base.load_extrinsic(tmp / "T_base_cam.json")
    return k, t_base_cam, None


def scenes(k: dict, t_base_cam: np.ndarray) -> list[tuple[float, float, float]]:
    """사진 속 자리 5곳 (u, v, Z). 가운데 1곳과 네 모서리 쪽 4곳. Z는 카메라 높이에서 물체 윗면 높이를 뺀 값이다."""
    z = float(t_base_cam[2, 3]) - OBJECT_TOP_Z_MM
    du, dv = EDGE * k["cx"], EDGE * k["cy"]
    return [(k["cx"], k["cy"], z), (k["cx"] - du, k["cy"] - dv, z), (k["cx"] + du, k["cy"] - dv, z), (k["cx"] - du, k["cy"] + dv, z), (k["cx"] + du, k["cy"] + dv, z)]


def to_base_xyz(u: float, v: float, z: float, k: dict, t_base_cam: np.ndarray) -> np.ndarray:
    return to_base.camera_to_base(t_base_cam, to_base.pixel_to_camera(u, v, z, k))


def target_pose(p: np.ndarray, limits: robot_io.Limits) -> robot_io.Pose:
    return robot_io.Pose(float(p[0]), float(p[1]), float(p[2]) + CLEARANCE_MM, limits.tool_rotation_deg)


def verdict(p_bad: np.ndarray, p_good: np.ndarray, limits: robot_io.Limits) -> str:
    """한 자리의 결과: 안전 검사에 걸리면 '거부', 통과하면 맞는 값과의 X, Y 거리(mm)."""
    why = stop_reason(lambda: robot_io.check_pose(limits, target_pose(p_bad, limits), SPEED_MM_S))
    return "거부" if why else f"{shift_mm(p_bad, p_good):.1f}"


def run_table(k: dict, t_tool_cam: np.ndarray, home_pose: robot_io.Pose, limits: robot_io.Limits) -> None:
    t_good = home.pose_matrix(home_pose) @ t_tool_cam
    spots = scenes(k, t_good)
    good = [to_base_xyz(u, v, z, k, t_good) for u, v, z in spots]
    print("틀리게 만든 값 → 어디서 멈추나, 안 멈추면 맞는 값과 몇 mm 다른가 (사진 속 자리 5곳의 베이스 X, Y 거리)")
    passed = []
    with tempfile.TemporaryDirectory() as d:
        for name, make in FAULTS:
            k_bad, t_bad = make(k, t_tool_cam)
            k_bad, t_base_bad, why = load_chain(k_bad, t_bad, home_pose, Path(d))
            if why:
                print(f"[{name}] 멈춤 — {why}")
                continue
            cells = [verdict(to_base_xyz(u, v, z, k_bad, t_base_bad), g, limits) for (u, v, z), g in zip(spots, good)]
            print(f"[{name}] 파일 검사는 통과 — " + "  ".join(f"{n} {c}" + ("" if c == "거부" else " mm") for n, c in zip(SCENE_NAMES, cells)))
            passed += [float(c) for c in cells if c != "거부"]
    if passed:
        print(f"검사를 통과한 고장의 어긋남은 최대 {max(passed):.1f} mm다. 코드 검사로는 못 잡고 자로 재야 알 수 있다.")


def run_move(k: dict, t_tool_cam: np.ndarray, home_pose: robot_io.Pose, limits: robot_io.Limits, target_path: Path) -> None:
    """우리 조 target.json의 물체를 고장 값으로 변환해 연습 로봇에 보낸다. 안전 검사가 어디서 막는지 본다."""
    target = to_base.read_json(target_path, "code/D5 폴더에서 python 2_pick_target.py를 먼저 실행하세요(연습이면 python 2_pick_target.py sample).")
    u, v, z = target["u"], target["v"], target["z_mm"]
    t_good = home.pose_matrix(home_pose) @ t_tool_cam
    p_good = to_base_xyz(u, v, z, k, t_good)
    print(f"우리 조 목표 물체: u {u}  v {v}  Z {z} mm → 맞는 베이스 좌표 X {p_good[0]:.1f}  Y {p_good[1]:.1f}  Z {p_good[2]:.1f} mm")
    with tempfile.TemporaryDirectory() as d:
        for name, make in FAULTS:
            k_bad, t_bad = make(k, t_tool_cam)
            k_bad, t_base_bad, why = load_chain(k_bad, t_bad, home_pose, Path(d))
            print(f"\n[{name}]")
            if why:
                print(f"  멈춤: {why}. 로봇에 명령을 보내지 않았다.")
                continue
            p_bad = to_base_xyz(u, v, z, k_bad, t_base_bad)
            print(f"  베이스 좌표 X {p_bad[0]:.1f}  Y {p_bad[1]:.1f}  Z {p_bad[2]:.1f} mm  (맞는 값과 X, Y {shift_mm(p_bad, p_good):.1f} mm 다름)")
            robot = robot_io.connect(False, limits)
            try:
                robot_io.move_to(robot, limits, target_pose(p_bad, limits), SPEED_MM_S)
            except robot_io.SafetyError as e:
                print(f"  안전 검사: {e} 이동 명령을 보내지 않았다.")
            finally:
                robot.close()


def main() -> None:
    args = sys.argv[1:]
    if args not in ([], ["move"], ["move", "sample"]):
        raise SystemExit("인자는 없거나 move, move sample이다. python 4_fault_inject.py, python 4_fault_inject.py move, python 4_fault_inject.py move sample")
    if not Path("4_fault_inject.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    limits = robot_io.load_limits()
    k = to_base.load_intrinsics()
    t_tool_cam, _ = home.load_tool_cam()
    home_pose = limits.home_pose or robot_io.PRACTICE_HOME_POSE
    print("홈 포즈:", "robot.json에 저장한 값" if limits.home_pose else "연습 로봇의 처음 자세 (robot.json에 홈 포즈가 아직 없다)")
    if args:
        run_move(k, t_tool_cam, home_pose, limits, Path("../D5/captures/sample/target.json") if args == ["move", "sample"] else to_base.TARGET_PATH)
    else:
        run_table(k, t_tool_cam, home_pose, limits)


if __name__ == "__main__":
    main()
