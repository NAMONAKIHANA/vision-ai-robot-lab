"""D3 7_robot_pick_path — 로봇 끝단을 「집는 자리에서 내렸다 올리고, 놓는 자리로 옮겨 내렸다 올리고, 돌아오기」 순서로 움직인다.

연습: python 7_robot_pick_path.py sample   연습 사진(captures/sample)과 연습 로봇. 이동 명령을 화면에 출력만 한다
      python 7_robot_pick_path.py          우리 조 사진(captures)과 연습 로봇
확인: python 7_robot_pick_path.py check    실습실 로봇의 상태만 읽는다. 로봇은 움직이지 않고 펜던트 스크립트도 필요 없다
실행: python 7_robot_pick_path.py real     우리 조 사진과 실습실 로봇. 펜던트에서 브리지 스크립트를 실행해야 하고, Enter를 눌러야 움직인다
- 집는 자리는 지금 로봇이 서 있는 자리다. 놓는 자리는 거기서 X로 MOVE_X_MM, Y로 MOVE_Y_MM 옮긴 자리다.
- 한 바퀴는 6번 이동이다: 내려감 → 올라옴 → 놓는 자리 위로 → 내려감 → 올라옴 → 처음 자리로. 옆으로 가는 이동은 늘 처음 높이에서 한다.
- 그리퍼는 없다. 내려간 자리에서 멈췄다가 올라오는 것까지만 한다. 물체 좌표로 가는 것은 D6부터다.
- 가장 최근 사진에서 가장 높은 물체를 찾아, 내려갔을 때 카메라와 물체 사이가 CLEAR_MM보다 가까우면 움직이지 않는다.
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

DOWN_MM = 50.0  # 한 번에 내려가는 거리 (mm)
MOVE_X_MM = 40.0  # 놓는 자리: 처음 자리에서 X로 옮기는 거리 (mm). 음수면 반대쪽
MOVE_Y_MM = 0.0  # 놓는 자리: 처음 자리에서 Y로 옮기는 거리 (mm)
REPEAT = 2  # 몇 바퀴 돌까
SPEED_MM_S = 20.0  # 이동 속도 (mm/s)
SPEED_MAX_MM_S = 20.0  # 속도 상한. SPEED_MM_S가 이보다 크면 움직이지 않는다
MOVE_MAX_MM = 50.0  # MOVE_X_MM, MOVE_Y_MM의 크기 상한
DOWN_MAX_MM = 50.0  # DOWN_MM 상한. 사진이 옛것이어도 이보다 더 내려가지 않는다
REPEAT_MAX = 5  # REPEAT 상한
TIMEOUT_S = 15.0  # 한 번 이동이 이 시간 안에 끝나지 않으면 멈춘다
CLEAR_MM = 200.0  # 가장 낮게 내려갔을 때 카메라와 가장 높은 물체 사이에 남아야 하는 거리 (mm)
TOL_MM = 1.0  # 허용 범위의 여유

ARGS = sys.argv[1:]
PRACTICE = "sample" in ARGS  # 연습 사진
REAL = "real" in ARGS  # 실습실 로봇을 움직인다
CHECK = "check" in ARGS  # 실습실 로봇의 상태만 읽는다
CAP = Path("captures/sample") if PRACTICE else Path("captures")


def load_robot_io():
    """../D6/robot_io.py를 파일 경로로 읽는다. 이 파일이 code/D3에 있든 code/D3/정답에 있든 code/D6를 찾는다."""
    here = Path(__file__).resolve().parent
    for root in (here.parent, here.parent.parent):
        path = root / "D6" / "robot_io.py"
        if path.exists():
            spec = importlib.util.spec_from_file_location("robot_io", path)
            module = importlib.util.module_from_spec(spec)
            sys.modules["robot_io"] = module
            spec.loader.exec_module(module)
            return module
    raise SystemExit("code/D6/robot_io.py가 없습니다. git pull로 code 폴더를 다시 받으세요.")


rio = load_robot_io()


def check_settings() -> None:
    """맨 위 값이 상한 안인지 본다. 걸리면 움직이지 않는다."""
    if not 0 < DOWN_MM <= DOWN_MAX_MM:
        raise SystemExit(f"DOWN_MM은 0보다 크고 {DOWN_MAX_MM:g} mm 이하로 씁니다.")
    if max(abs(MOVE_X_MM), abs(MOVE_Y_MM)) > MOVE_MAX_MM:
        raise SystemExit(f"MOVE_X_MM, MOVE_Y_MM은 ±{MOVE_MAX_MM:g} mm 안에서만 씁니다.")
    if MOVE_X_MM == 0 and MOVE_Y_MM == 0:
        raise SystemExit("MOVE_X_MM, MOVE_Y_MM이 모두 0이면 놓는 자리가 집는 자리와 같습니다. 하나를 0이 아닌 값으로 바꾸세요.")
    if not 1 <= REPEAT <= REPEAT_MAX:
        raise SystemExit(f"REPEAT는 1~{REPEAT_MAX}로 씁니다.")


def clearance_mm() -> float:
    """가장 최근 사진에서 물체를 찾아, 가장 낮게 내려갔을 때 카메라와 가장 높은 물체 사이에 남는 거리(mm)를 구한다."""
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
    clear = floor_mm - tallest - DOWN_MM
    if clear < CLEAR_MM:
        raise SystemExit(f"{DOWN_MM:g} mm 내려가면 카메라와 가장 높은 물체 사이가 {clear:.0f} mm로 {CLEAR_MM:g} mm보다 가까워 움직이지 않습니다.")
    print(f"{DOWN_MM:g} mm 내려가도 카메라와 가장 높은 물체 사이에 {clear:.0f} mm가 남습니다.")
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
    """처음 자리와 놓는 자리를 잇는 상자 안에서만, Z는 DOWN_MM 아래까지만 허용한다. 그 밖의 목표는 move_to()가 거부한다."""
    low = start.z_mm - DOWN_MM
    xs = sorted((start.x_mm, start.x_mm + MOVE_X_MM))
    ys = sorted((start.y_mm, start.y_mm + MOVE_Y_MM))
    return rio.Limits(
        practice=not REAL,
        ip=ROBOT_IP,
        z_min_mm=low,
        workspace_mm=((xs[0] - TOL_MM, xs[1] + TOL_MM), (ys[0] - TOL_MM, ys[1] + TOL_MM), (low, start.z_mm + TOL_MM)),
        speed_max_mm_s=SPEED_MAX_MM_S,
        timeout_s=TIMEOUT_S,
        tool_rotation_deg=start.rotation_deg,
    )


def pose_at(start, dx: float, dy: float, dz: float):
    """처음 자리에서 (dx, dy, dz) mm 옮긴 자리. 자세는 그대로 둔다."""
    return rio.Pose(start.x_mm + dx, start.y_mm + dy, start.z_mm + dz, start.rotation_deg)


def pick_path(robot) -> None:
    """집는 자리와 놓는 자리를 REPEAT바퀴 돈다."""
    start = robot.tool_pose()
    limits = limits_around(start)
    # TODO(빈칸 1): 집는 자리에서 내려간 자리. 처음 자리에서 Z만 DOWN_MM 아래다.
    pick_down = pose_at(start, 0, 0, ____)
    # TODO(빈칸 2): 놓는 자리 위. 처음 높이 그대로, X와 Y만 옮긴다.
    place_up = pose_at(start, ____, ____, 0)
    place_down = pose_at(start, MOVE_X_MM, MOVE_Y_MM, -DOWN_MM)
    # TODO(빈칸 3): 한 바퀴의 순서에서 빠진 자리 하나. 옆으로 가는 이동은 처음 높이에서만 한다.
    path = [("집는 자리 아래", pick_down), ("집는 자리 위", start), ("놓는 자리 위", ____), ("놓는 자리 아래", place_down), ("놓는 자리 위", place_up), ("집는 자리 위", start)]
    for (_, a), (name, b) in zip([("", start)] + path, path):
        if (a.x_mm, a.y_mm) != (b.x_mm, b.y_mm) and not (a.z_mm == b.z_mm == start.z_mm):
            raise SystemExit(f"멈춤: 「{name}」로 가는 이동이 처음 높이가 아닌 곳에서 옆으로 갑니다. 옆으로 가는 이동은 처음 높이에서만 하도록 순서를 고치세요.")
    length = sum(math.dist((a.x_mm, a.y_mm, a.z_mm), (b.x_mm, b.y_mm, b.z_mm)) for (_, a), (_, b) in zip([("", start)] + path, path))
    print(f"처음 자리 X {start.x_mm:.1f} Y {start.y_mm:.1f} Z {start.z_mm:.1f} mm, 놓는 자리 X {place_up.x_mm:.1f} Y {place_up.y_mm:.1f} mm")
    print(f"한 바퀴 {len(path)}번 이동 {length:.0f} mm, {REPEAT}바퀴, 속도 {SPEED_MM_S:g} mm/s, 예상 {length * REPEAT / SPEED_MM_S:.0f} s")
    if REAL:
        input("로봇 둘레에 손과 물건이 없는지 보고, 한 명이 펜던트 비상정지에 손을 올린 뒤 Enter를 누르세요. 그만두려면 Ctrl+C.")
    for lap in range(1, REPEAT + 1):
        for name, target in path:
            rio.move_to(robot, limits, target, SPEED_MM_S)
            now = robot.tool_pose()
            print(f"{lap}바퀴 {name}: X {now.x_mm:.1f} Y {now.y_mm:.1f} Z {now.z_mm:.1f}")
    end = robot.tool_pose()
    moved = math.dist((start.x_mm, start.y_mm, start.z_mm), (end.x_mm, end.y_mm, end.z_mm))
    print(f"끝. 처음 자리와 지금 자리의 차이 {moved:.2f} mm")


def main() -> None:
    if "_" * 4 in Path(__file__).read_text(encoding="utf-8"):
        raise SystemExit("7_robot_pick_path.py에 빈칸이 남았습니다. 빈칸을 모두 채운 뒤 다시 실행하세요.")
    if CHECK:
        show_state()
        return
    if REAL and PRACTICE:
        raise SystemExit("real은 우리 조 사진으로만 실행합니다. sample을 빼고 python 7_robot_pick_path.py real로 실행하세요.")
    check_settings()
    clearance_mm()
    if REAL:
        robot = open_real(True)
    else:
        print("연습 로봇으로 실행합니다. 실습실 로봇은 움직이지 않습니다.")
        robot = rio.FakeRobot()
    try:
        pick_path(robot)
    except rio.SafetyError as e:
        raise SystemExit(f"멈춤: {e}") from None
    finally:
        robot.close()


if __name__ == "__main__":
    main()
