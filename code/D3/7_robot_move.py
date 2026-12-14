"""D3 7_robot_move — 실행 중에 dx dy dz(mm)를 입력하면 로봇 끝단이 지금 자리에서 그만큼 가서 그 자리에 머문다.

연습: python 7_robot_move.py sample   연습 사진(captures/sample)과 연습 로봇. 이동 명령을 화면에 출력만 한다
      python 7_robot_move.py          우리 조 사진(captures)과 연습 로봇
확인: python 7_robot_move.py check    실습실 로봇의 상태만 읽는다. 로봇은 움직이지 않는다. 상태 포트가 닫힌 로봇은 펜던트에서 브리지 스크립트를 실행해야 읽는다
실행: python 7_robot_move.py real     우리 조 사진과 실습실 로봇. 펜던트에서 브리지 스크립트를 실행해야 한다
- 입력은 「0 0 -50」처럼 dx dy dz를 띄어 적고 Enter다. 좌표(X, Y, Z)는 프로그램이 로봇에서 읽고 계산해 화면에 보여 준다.
- 로봇은 간 자리에 머문다. 다음 입력은 그 자리에서 다시 잰다. home을 입력하면 처음 자리로 돌아가고, q를 입력하면 끝낸다.
- 한 번에 가는 거리는 STEP_MAX_MM(50 mm)까지, 처음 자리에서는 RANGE_MAX_MM(100 mm)까지다. 넘는 입력은 움직이지 않고 다시 묻는다.
- 실습실 로봇(real)은 움직이기 전에 목표 자리를 보여 주고 한 번 더 묻는다. y를 입력해야 움직인다.
- 처음 자리는 사진을 찍은 자리다. 실습실 로봇은 captures/robot_start.json에 적어 두고 다음 실행에도 쓴다. 빈 작업대를 다시 찍으면 새로 잡는다.
- 가장 최근 사진에서 가장 높은 물체를 찾아, 목표 자리에서 카메라와 물체 사이가 CLEAR_MM보다 가까우면 움직이지 않는다.
- 이동은 ../D6/robot_io.py의 move_to()를 거친다. 비상정지, 범위, 속도, 제한 시간 검사에 걸리면 움직이지 않고 멈춘다.
- 이동 중에 세우려면 펜던트의 비상정지를 누른다. 키보드로는 세울 수 없다.
- 카메라가 손목에 달려 있다. 사진을 더 찍기 전에는 home으로 처음 자리에 돌아간다. 비상정지로 세웠으면 빈 작업대부터 다시 찍는다.
"""

import importlib.util
import json
import math
import sys
import time
from pathlib import Path

import cv2
import numpy as np

import find_objects as fo

# 칠판의 우리 조 로봇 IP. 예: "192.168.3.10"
ROBOT_IP = None

STEP_MAX_MM = 50.0  # 한 번에 가는 거리 상한
RANGE_MAX_MM = 100.0  # 처음 자리에서 떨어질 수 있는 거리 상한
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
START_PATH = CAP / "robot_start.json"  # 실습실 로봇의 처음 자리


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


def xyz(pose) -> tuple[float, float, float]:
    return (pose.x_mm, pose.y_mm, pose.z_mm)


def room_mm() -> float:
    """가장 최근 사진에서 물체를 찾아, 처음 자리에서 카메라와 가장 높은 물체 사이의 거리(mm)를 구한다."""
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
    return floor_mm - tallest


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
        if robot.sees_safety():
            print("움직여도 되는 상태:", "예" if robot.estop_released() else "아니오 (비상정지, 충돌, 안전 정지 가운데 하나가 걸려 있다)")
        else:
            print("움직여도 되는 상태: 이 PC에서 알 수 없습니다. 펜던트 화면으로 확인하세요.")
    finally:
        robot.close()


def first_pose(robot):
    """처음 자리(사진을 찍은 자리). 실습실 로봇은 robot_start.json에 적어 두고, 빈 작업대 사진이 그보다 새것이면 지금 자리로 새로 잡는다."""
    now = robot.tool_pose()
    if not REAL:
        return now
    if START_PATH.exists() and START_PATH.stat().st_mtime >= (CAP / "floor_depth.tiff").stat().st_mtime:
        saved = json.loads(START_PATH.read_text(encoding="utf-8"))
        return rio.Pose(saved["x_mm"], saved["y_mm"], saved["z_mm"], now.rotation_deg)
    START_PATH.write_text(json.dumps({"x_mm": now.x_mm, "y_mm": now.y_mm, "z_mm": now.z_mm}), encoding="utf-8")
    return now


def read_offset(line: str) -> tuple[float, float, float] | None:
    """「0 0 -50」 같은 입력을 (dx, dy, dz)로 바꾼다. 숫자 셋이 아니면 None."""
    try:
        values = [float(part) for part in line.replace(",", " ").split()]
    except ValueError:
        return None
    if len(values) != 3 or not all(math.isfinite(v) for v in values):
        return None
    return (values[0], values[1], values[2])


def pose_at(start, dx: float, dy: float, dz: float):
    """start에서 (dx, dy, dz) mm 옮긴 자리. 자세는 그대로 둔다."""
    return rio.Pose(start.x_mm + dx, start.y_mm + dy, start.z_mm + dz, start.rotation_deg)


def why_not(first, now, target, room: float) -> str | None:
    """target으로 가면 안 되는 이유. 가도 되면 None."""
    step = math.dist(xyz(now), xyz(target))
    if step == 0:
        return "세 값이 모두 0입니다."
    if step > STEP_MAX_MM:
        return f"한 번에 가는 거리가 {step:.1f} mm입니다. {STEP_MAX_MM:g} mm 이하로 줄이세요."
    away = math.dist(xyz(first), xyz(target))
    if away > RANGE_MAX_MM:
        return f"목표 자리가 처음 자리에서 {away:.1f} mm입니다. 처음 자리에서 {RANGE_MAX_MM:g} mm 안에서만 움직입니다."
    clear = room - max(0.0, first.z_mm - target.z_mm)
    if clear < CLEAR_MM:
        return f"목표 자리에서 카메라와 가장 높은 물체 사이가 {clear:.0f} mm로 {CLEAR_MM:g} mm보다 가깝습니다."
    return None


def limits_between(now, target):
    """지금 자리와 목표 자리를 잇는 상자 안만 허용한다. 그 밖의 목표는 move_to()가 거부한다."""
    box = [tuple(sorted(pair)) for pair in zip(xyz(now), xyz(target))]
    return rio.Limits(
        practice=not REAL,
        ip=ROBOT_IP,
        z_min_mm=box[2][0] - TOL_MM,
        workspace_mm=tuple((low - TOL_MM, high + TOL_MM) for low, high in box),
        speed_max_mm_s=SPEED_MAX_MM_S,
        timeout_s=TIMEOUT_S,
        tool_rotation_deg=now.rotation_deg,
    )


def move(robot, target) -> bool:
    """지금 자리에서 target으로 한 번 간다. 실습실 로봇은 먼저 확인을 받고, 취소하면 False."""
    now = robot.tool_pose()
    step = math.dist(xyz(now), xyz(target))
    print(f"목표 자리 X {target.x_mm:.1f} Y {target.y_mm:.1f} Z {target.z_mm:.1f}, 가는 거리 {step:.1f} mm, 예상 {step / SPEED_MM_S:.1f} s")
    if REAL and not confirmed():
        print("취소했습니다. 로봇은 움직이지 않았습니다.")
        return False
    began = time.monotonic()
    rio.move_to(robot, limits_between(now, target), target, SPEED_MM_S)
    took = time.monotonic() - began
    now = robot.tool_pose()
    print(f"도착: X {now.x_mm:.1f} Y {now.y_mm:.1f} Z {now.z_mm:.1f}, 걸린 시간 {took:.1f} s")
    return True


def go_home(robot, first) -> None:
    """처음 자리로 돌아간다. 멀면 STEP_MAX_MM 이하로 나눠 간다."""
    now = robot.tool_pose()
    away = math.dist(xyz(first), xyz(now))
    if away < 0.05:
        print("이미 처음 자리입니다.")
        return
    if away > RANGE_MAX_MM + TOL_MM:
        print(f"지금 자리가 처음 자리에서 {away:.1f} mm입니다. 이 프로그램이 옮긴 거리가 아니라서 움직이지 않습니다. 강사를 부르세요.")
        return
    count = math.ceil(away / STEP_MAX_MM)
    for i in range(1, count + 1):
        left = 1 - i / count  # 남은 거리의 비율
        if not move(robot, pose_at(first, (now.x_mm - first.x_mm) * left, (now.y_mm - first.y_mm) * left, (now.z_mm - first.z_mm) * left)):
            return


def confirmed() -> bool:
    """실습실 로봇을 움직이기 전에 한 번 더 묻는다. y만 「예」다."""
    try:
        return input("이 자리로 움직이려면 y를 입력하고 Enter. 그 밖의 입력은 취소 > ").strip().lower() == "y"
    except EOFError:
        return False


def ask() -> str:
    try:
        return input("dx dy dz > ").strip().lower()
    except EOFError:
        return "q"


def jog(robot, room: float) -> None:
    """입력을 받을 때마다 한 번씩 간다. q를 입력하면 끝낸다."""
    first = first_pose(robot)
    print(f"처음 자리 X {first.x_mm:.1f} Y {first.y_mm:.1f} Z {first.z_mm:.1f} mm")
    print(f"옮길 거리 dx dy dz를 mm로 띄어 적고 Enter. 예: 0 0 -50. 한 번에 {STEP_MAX_MM:g} mm까지. home = 처음 자리로, q = 끝내기")
    if REAL:
        print("값을 입력하면 목표 자리를 보여 주고 한 번 더 묻습니다. y를 입력하면 로봇이 움직입니다. 로봇 둘레에서 손을 빼고, 한 명이 펜던트 비상정지에 손을 올리세요.")
    while True:
        now = robot.tool_pose()
        print(f"지금 자리 X {now.x_mm:.1f} Y {now.y_mm:.1f} Z {now.z_mm:.1f}")
        line = ask()
        if line == "q":
            break
        if line == "home":
            go_home(robot, first)
            continue
        offset = read_offset(line)
        if offset is None:
            print("숫자 셋을 띄어 적으세요. 예: 0 0 -50")
            continue
        target = pose_at(now, *offset)
        reason = why_not(first, now, target, room)
        if reason:
            print(f"움직이지 않습니다. {reason}")
            continue
        move(robot, target)
    away = math.dist(xyz(first), xyz(robot.tool_pose()))
    print(f"끝. 처음 자리와 지금 자리의 차이 {away:.2f} mm")
    if away > TOL_MM:
        print("사진을 더 찍기 전에 다시 실행해 home으로 처음 자리에 돌아가세요.")


def main() -> None:
    if CHECK:
        show_state()
        return
    if REAL and PRACTICE:
        raise SystemExit("real은 우리 조 사진으로만 실행합니다. sample을 빼고 python 7_robot_move.py real로 실행하세요.")
    room = room_mm()
    if REAL:
        robot = open_real(True)
    else:
        print("연습 로봇으로 실행합니다. 실습실 로봇은 움직이지 않습니다.")
        robot = rio.FakeRobot()
    try:
        jog(robot, room)
    except rio.SafetyError as e:
        raise SystemExit(f"멈춤: {e}") from None
    finally:
        robot.close()


if __name__ == "__main__":
    main()
