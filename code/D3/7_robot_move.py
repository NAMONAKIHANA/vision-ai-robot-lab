"""D3 7_robot_move — 맨 위에 적은 dx, dy, dz(mm)만큼 로봇 끝단을 현위치에서 옮겼다가 처음 자리로 돌아온다.

연습: python 7_robot_move.py sample   연습 사진(captures/sample)과 연습 로봇. 이동 명령을 화면에 출력만 한다
      python 7_robot_move.py          우리 조 사진(captures)과 연습 로봇
확인: python 7_robot_move.py check    실습실 로봇의 상태만 읽는다. 로봇은 움직이지 않고 펜던트 스크립트도 필요 없다
실행: python 7_robot_move.py real     우리 조 사진과 실습실 로봇. 펜던트에서 브리지 스크립트를 실행해야 하고, Enter를 눌러야 움직인다
- 적는 값은 현위치에서 옮길 거리 DX_MM, DY_MM, DZ_MM뿐이다. 좌표(X, Y, Z)는 프로그램이 로봇에서 읽고 계산해 화면에 보여 준다.
- 한 번에 가는 거리는 STEP_MAX_MM(50 mm)까지다. 넘으면 움직이지 않는다.
- 이동은 2번이다: 목표 자리로 → 처음 자리로. 물체 좌표로 가는 것은 D6부터다.
- 가장 최근 사진에서 가장 높은 물체를 찾아, 목표 자리에서 카메라와 물체 사이가 CLEAR_MM보다 가까우면 움직이지 않는다.
- 이동은 ../D6/robot_io.py의 move_to()를 거친다. 비상정지, 최저 높이, 범위, 속도, 제한 시간 검사에 걸리면 움직이지 않고 멈춘다.
- 이동 중에 세우려면 펜던트의 비상정지를 누른다. 키보드로는 세울 수 없다.
- 끝나면 처음 자리로 돌아온다. 비상정지로 세웠으면 카메라 자리가 바뀐 것이므로 빈 작업대부터 다시 찍는다.
"""

import importlib.util
import math
import sys
from pathlib import Path

import cv2
import numpy as np

import find_objects as fo

# 칠판의 우리 조 로봇 IP. 예: "192.168.3.10"
ROBOT_IP = None

# 현위치에서 옮길 거리 (mm). 여기 세 값만 바꾼다
DX_MM = 0.0  # X로 옮길 거리. 음수면 반대쪽
DY_MM = 0.0  # Y로 옮길 거리. 음수면 반대쪽
DZ_MM = -50.0  # Z로 옮길 거리. 위가 +, 아래가 -

STEP_MAX_MM = 50.0  # 한 번에 가는 거리 상한. 넘으면 움직이지 않는다
SPEED_MM_S = 20.0  # 이동 속도 (mm/s)
SPEED_MAX_MM_S = 20.0  # 속도 상한. SPEED_MM_S가 이보다 크면 움직이지 않는다
TIMEOUT_S = 15.0  # 한 번 이동이 이 시간 안에 끝나지 않으면 멈춘다
CLEAR_MM = 200.0  # 목표 자리에서 카메라와 가장 높은 물체 사이에 남아야 하는 거리 (mm)
TOL_MM = 1.0  # 허용 범위의 여유

ARGS = sys.argv[1:]
PRACTICE = "sample" in ARGS  # 연습 사진
REAL = "real" in ARGS  # 실습실 로봇을 움직인다
CHECK = "check" in ARGS  # 실습실 로봇의 상태만 읽는다
CAP = Path("captures/sample") if PRACTICE else Path("captures")


def load_robot_io():
    """../D6/robot_io.py를 파일 경로로 읽는다."""
    path = Path(__file__).resolve().parent.parent / "D6" / "robot_io.py"
    if not path.exists():
        raise SystemExit("code/D6/robot_io.py가 없습니다. git pull로 code 폴더를 다시 받으세요.")
    spec = importlib.util.spec_from_file_location("robot_io", path)
    module = importlib.util.module_from_spec(spec)
    sys.modules["robot_io"] = module
    spec.loader.exec_module(module)
    return module


rio = load_robot_io()


def step_mm() -> float:
    """적은 값으로 한 번에 가는 거리 (mm)."""
    return math.hypot(DX_MM, DY_MM, DZ_MM)


def check_settings() -> None:
    """맨 위 값이 상한 안인지 본다. 걸리면 움직이지 않는다."""
    step = step_mm()
    if step == 0:
        raise SystemExit("DX_MM, DY_MM, DZ_MM이 모두 0입니다. 하나를 0이 아닌 값으로 바꾸세요.")
    if step > STEP_MAX_MM:
        raise SystemExit(f"한 번에 가는 거리가 {step:.1f} mm입니다. DX_MM, DY_MM, DZ_MM을 줄여 {STEP_MAX_MM:g} mm 이하로 맞추세요.")


def clearance_mm() -> float:
    """가장 최근 사진에서 물체를 찾아, 목표 자리에서 카메라와 가장 높은 물체 사이에 남는 거리(mm)를 구한다."""
    floor = cv2.imread(str(CAP / "floor_depth.tiff"), cv2.IMREAD_UNCHANGED)
    shots = sorted(CAP.glob("depth_*.tiff"))
    if floor is None or not shots:
        how = "python 0_make_sample.py" if PRACTICE else "1_capture_shots.py"
        raise SystemExit(f"{CAP.as_posix()}에 floor_depth.tiff, depth_*.tiff가 없습니다. code/D3 폴더에서 실행했는지 보고, {how}를 먼저 실행하세요.")
    depth = cv2.imread(str(shots[-1]), cv2.IMREAD_UNCHANGED)
    objects, _ = fo.find_objects(floor, depth)
    floor_mm = float(np.median(floor[floor > 0]))  # 카메라에서 바닥까지 거리
    tallest = max((o["height"] for o in objects), default=0.0)
    print(f"{shots[-1].name}: 물체 {len(objects)}개, 가장 높은 물체 {tallest:.1f} mm, 카메라에서 바닥까지 {floor_mm:.0f} mm")
    clear = floor_mm - tallest - max(0.0, -DZ_MM)
    if clear < CLEAR_MM:
        raise SystemExit(f"목표 자리에서 카메라와 가장 높은 물체 사이가 {clear:.0f} mm로 {CLEAR_MM:g} mm보다 가까워 움직이지 않습니다.")
    print(f"목표 자리에서 카메라와 가장 높은 물체 사이에 {clear:.0f} mm가 남습니다.")
    return clear


def open_real(bridge: bool):
    """실습실 로봇에 연결한다. bridge가 False면 상태만 읽는다."""
    if not ROBOT_IP:
        raise SystemExit("맨 위 ROBOT_IP에 칠판의 우리 조 로봇 IP를 넣으세요.")
    try:
        robot = rio.RealRobot(ROBOT_IP, bridge)
        try:
            robot.wait_ready()
        except BaseException:
            robot.close()
            raise
    except rio.SafetyError as e:
        raise SystemExit(f"로봇 연결 실패: {e}") from None
    return robot


def show_state() -> None:
    """실습실 로봇의 상태를 읽어 보여 준다. 로봇은 움직이지 않는다."""
    robot = open_real(False)
    try:
        pose = robot.tool_pose()
        print(f"끝단: X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f} mm  자세 {tuple(round(a, 1) for a in pose.rotation_deg)}°")
        print("움직여도 되는 상태:", "예" if robot.estop_released() else "아니오 (비상정지, 충돌, 안전 정지 가운데 하나가 걸려 있다)")
    finally:
        robot.close()


def limits_around(start):
    """처음 자리와 목표 자리를 잇는 상자 안만 허용한다. 그 밖의 목표는 move_to()가 거부한다."""
    xs = sorted((start.x_mm, start.x_mm + DX_MM))
    ys = sorted((start.y_mm, start.y_mm + DY_MM))
    zs = sorted((start.z_mm, start.z_mm + DZ_MM))
    return rio.Limits(
        practice=not REAL,
        ip=ROBOT_IP,
        z_min_mm=zs[0] - TOL_MM,
        workspace_mm=((xs[0] - TOL_MM, xs[1] + TOL_MM), (ys[0] - TOL_MM, ys[1] + TOL_MM), (zs[0] - TOL_MM, zs[1] + TOL_MM)),
        speed_max_mm_s=SPEED_MAX_MM_S,
        timeout_s=TIMEOUT_S,
        tool_rotation_deg=start.rotation_deg,
    )


def pose_at(start, dx: float, dy: float, dz: float):
    """처음 자리에서 (dx, dy, dz) mm 옮긴 자리. 자세는 그대로 둔다."""
    return rio.Pose(start.x_mm + dx, start.y_mm + dy, start.z_mm + dz, start.rotation_deg)


def move_and_return(robot) -> None:
    """현위치에서 (DX_MM, DY_MM, DZ_MM)만큼 갔다가 처음 자리로 돌아온다."""
    start = robot.tool_pose()  # 지금 자리
    limits = limits_around(start)
    target = pose_at(start, DX_MM, DY_MM, DZ_MM)  # 목표 자리 = 처음 자리 + 옮길 거리
    step = step_mm()
    print(f"처음 자리 X {start.x_mm:.1f} Y {start.y_mm:.1f} Z {start.z_mm:.1f} mm")
    print(f"옮길 거리 dx {DX_MM:g} dy {DY_MM:g} dz {DZ_MM:g} mm → 목표 자리 X {target.x_mm:.1f} Y {target.y_mm:.1f} Z {target.z_mm:.1f} mm")
    print(f"가는 거리 {step:.1f} mm, 속도 {SPEED_MM_S:g} mm/s, 갔다 오는 데 예상 {2 * step / SPEED_MM_S:.1f} s")
    if REAL:
        input("로봇 둘레에 손과 물건이 없는지 보고, 한 명이 펜던트 비상정지에 손을 올린 뒤 Enter를 누르세요. 그만두려면 Ctrl+C.")
    rio.move_to(robot, limits, target, SPEED_MM_S)
    now = robot.tool_pose()
    print(f"도착: X {now.x_mm:.1f} Y {now.y_mm:.1f} Z {now.z_mm:.1f}")
    rio.move_to(robot, limits, start, SPEED_MM_S)
    end = robot.tool_pose()
    print(f"돌아옴: X {end.x_mm:.1f} Y {end.y_mm:.1f} Z {end.z_mm:.1f}")
    moved = math.dist((start.x_mm, start.y_mm, start.z_mm), (end.x_mm, end.y_mm, end.z_mm))
    print(f"끝. 처음 자리와 지금 자리의 차이 {moved:.2f} mm")


def main() -> None:
    if CHECK:
        show_state()
        return
    if REAL and PRACTICE:
        raise SystemExit("real은 우리 조 사진으로만 실행합니다. sample을 빼고 python 7_robot_move.py real로 실행하세요.")
    check_settings()
    clearance_mm()
    if REAL:
        robot = open_real(True)
    else:
        print("연습 로봇으로 실행합니다. 실습실 로봇은 움직이지 않습니다.")
        robot = rio.FakeRobot()
    try:
        move_and_return(robot)
    except rio.SafetyError as e:
        raise SystemExit(f"멈춤: {e}") from None
    finally:
        robot.close()


if __name__ == "__main__":
    main()
