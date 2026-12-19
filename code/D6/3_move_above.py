"""D6 실습 3, 4 — base_target.json의 물체 중심 위 띄우는 높이로 끝단을 보낸다. 내려가서 집지 않는다.

실행: python 3_move_above.py         연습 로봇 (화면 출력만. 아무것도 움직이지 않는다)
      python 3_move_above.py real    실제 로봇 HCR-3A (강사와 함께, 비상정지 버튼 옆에 한 사람)
      real 뒤에 하나를 더 붙이면 이동 종류가 바뀐다(실습 4, 5). 연습 로봇도 같다.
        repeat   같은 자리로 다시 이동 (같은 base_target.json, 반복했을 때 흔들리는 정도)
        low      띄우는 높이를 50 mm로 낮춰 이동 (높이에 따라 ΔX, ΔY가 달라지는지)
        offset   offset.json의 dx_mm, dy_mm를 목표 X, Y에 더해 이동 (5_make_offset.py가 만든 보정값)
- 이동은 robot_io.move_to 한 곳을 거친다. 이동 전 검사에 실패하면 출발하지 않는다. 제한 시간 초과는 실제 정지를 보장하지 않는다
- 연습 파일(0_make_sample.py가 만든 것)로 계산한 base_target.json으로는 실제 로봇을 움직이지 않는다
필요: base_target.json (2_to_base.py), robot.json(1_save_home.py가 홈 포즈를 저장한 것)
흐름: 홈 포즈에서 시작(아니면 홈으로 돌려놓고 멈춘다) → 물체 위로 이동 → 자로 잰 뒤 Enter → 곧게 올린 뒤 홈 포즈로 관절 이동
      사진은 로봇이 홈 포즈에 있을 때 찍는다(카메라가 손목에 달려 있어 자세가 다르면 카메라 위치도 다르다). 그래서 시작도 홈이어야 하고, 끝나면 다시 홈에 서 있어야 다음 사진을 찍을 수 있다
결과: 도착하면 captures/move_log.csv에 목표와 이동 종류(kind)를 한 줄 덧붙인다. 제출 파일이다
"""

import json
import sys
from pathlib import Path

import robot_io

BASE_PATH = Path("base_target.json")
CLEARANCE_MM = 100.0  # 띄우는 높이: 물체 윗면에서 끝단까지 높이(mm). 끝단 길이와 TCP 설정(로봇에 끝단 위치를 알려 주는 설정)은 강사가 확인한다
SPEED_MM_S = 20.0  # robot.json의 speed_max_mm_s 이하
LOW_CLEARANCE_MM = 50.0  # low 이동의 띄우는 높이
OFFSET_PATH = Path("offset.json")
KINDS = ("repeat", "low", "offset")  # real 뒤에 붙일 수 있는 이동 종류. 안 붙이면 trial(5회 측정)
LOG_PATH = Path("captures") / "move_log.csv"


def append_log(real: bool, name: str, pose: robot_io.Pose, clearance: float, kind: str) -> None:
    """도착한 이동의 목표 좌표를 move_log.csv 끝에 한 줄 덧붙인다."""
    LOG_PATH.parent.mkdir(exist_ok=True)
    new_file = not LOG_PATH.exists()
    with LOG_PATH.open("a", encoding="utf-8", newline="") as f:
        if new_file:
            f.write("mode,name,x_mm,y_mm,z_mm,clearance_mm,kind\n")
        f.write(f"{'real' if real else 'practice'},{name},{pose.x_mm:.1f},{pose.y_mm:.1f},{pose.z_mm:.1f},{clearance:.1f},{kind}\n")


def parse_args(args: list[str]) -> tuple[bool, str]:
    """(실제 로봇인가, 이동 종류). 이동 종류는 trial(5회 측정) 또는 KINDS 중 하나다."""
    rest = [a for a in args if a != "real"]
    if len(args) - len(rest) > 1 or len(rest) > 1 or any(a not in KINDS for a in rest):
        raise SystemExit(f"모드는 소문자 real만 쓴다. real 뒤에는 {', '.join(KINDS)} 중 하나만 붙일 수 있다. 입력한 인자: '{' '.join(args)}'. 연습은 인자 없이 python 3_move_above.py, 실제 장비는 python 3_move_above.py real")
    return "real" in args, rest[0] if rest else "trial"


def load_offset(real: bool) -> dict:
    """offset.json의 dx_mm, dy_mm. 실제 로봇에는 practice가 false인 값만 쓴다."""
    if not OFFSET_PATH.exists():
        raise SystemExit("offset.json이 없습니다. python 5_make_offset.py를 먼저 실행하세요(연습은 python 5_make_offset.py sample).")
    try:
        data = json.loads(OFFSET_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise SystemExit("offset.json이 깨져 있습니다. 5_make_offset.py를 다시 실행해 새로 만드세요.") from None
    if not all(isinstance(data.get(k), (int, float)) for k in ("dx_mm", "dy_mm")):
        raise SystemExit("offset.json의 dx_mm, dy_mm가 숫자가 아닙니다. 5_make_offset.py를 다시 실행하세요.")
    if real and data.get("practice") is not False:
        raise SystemExit("offset.json이 연습 값입니다. 실습 4의 자로 잰 5회로 python 5_make_offset.py를 실행해 실제 장비 값을 만드세요.")
    return data


def main() -> None:
    real, kind = parse_args(sys.argv[1:])
    if not BASE_PATH.exists():
        raise SystemExit("base_target.json이 없습니다. 2_to_base.py를 먼저 실행하세요(연습은 python 2_to_base.py sample).")
    try:
        base = json.loads(BASE_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise SystemExit("base_target.json이 깨져 있습니다. 2_to_base.py를 다시 실행해 새로 만드세요.") from None
    limits = robot_io.load_limits()
    if real and base.get("practice") is not False:
        raise SystemExit("base_target.json을 연습 파일로 계산했습니다. 실제 장비 intrinsics.json, T_base_cam.json으로 다시 계산하세요.")

    clearance = LOW_CLEARANCE_MM if kind == "low" else CLEARANCE_MM
    x, y = base["x_mm"], base["y_mm"]
    if kind == "offset":
        offset = load_offset(real)
        print(f"보정: 목표 X {x:.1f} → {x + offset['dx_mm']:.1f}  Y {y:.1f} → {y + offset['dy_mm']:.1f} mm  (offset.json {offset['dx_mm']:+.2f}, {offset['dy_mm']:+.2f})")
        x, y = x + offset["dx_mm"], y + offset["dy_mm"]
    pose = robot_io.Pose(x, y, base["z_mm"] + clearance, limits.tool_rotation_deg)
    print(f"목표: {base['name']} 중심 위 {clearance:.0f} mm  X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f} mm" + ("" if kind == "trial" else f"  (이동 종류 {kind})"))
    robot = robot_io.connect(real, limits)
    try:
        if real:
            input("비상정지 버튼 옆에 한 사람이 서 있고 로봇 주변이 비었으면 Enter > ")
        robot_io.require_home(robot, limits)  # 홈이 아니었으면 그 사이 찍은 사진은 쓰지 못한다
        robot_io.move_to(robot, limits, pose, SPEED_MM_S)
        append_log(real, base["name"], pose, clearance, kind)
        print("도착. 끝단 바로 아래와 물체 중심 표시 사이를 자로 잰다(실습 4).")
        if real:
            input("자로 잰 뒤 Enter를 누르면 홈 포즈로 돌아갑니다(관절 이동) > ")
        else:
            print("연습: 자로 재는 단계입니다. Enter를 누른 것으로 보고 홈 포즈로 돌아갑니다.")
        robot_io.move_home(robot, limits)  # 직선 이동은 특이점에 걸릴 수 있어 관절 이동으로 돌아온다
        print("홈 포즈로 돌아왔습니다.")
    except robot_io.SafetyError as e:
        raise SystemExit(f"안전 검사: {e}") from None
    finally:
        robot.close()


if __name__ == "__main__":
    main()
