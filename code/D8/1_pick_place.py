"""D8 실습 1~4 — D7 경유점 6개를 지나며 2번에서 DO를 켜고 5번에서 끈다. gripper_io.py의 GRIP_DEPTH_MM을 넣으면 윗면 아래로 내려가 물체를 집어 옮긴다.

  홈 포즈 → 1 물체 위 → 2 집는 높이 [DO 켬] → 3 다시 물체 위 → 4 놓을 곳 위 → 5 놓는 높이 [DO 끔] → 6 다시 놓을 곳 위 → 홈 포즈
실행: python 1_pick_place.py         연습 로봇과 연습 그리퍼 (화면 출력만. 아무것도 움직이지 않는다)
      python 1_pick_place.py real    실제 로봇 HCR-3A와 DO (조가 스스로 실행한다. 비상정지 버튼 옆에 한 사람. 필요하면 강사를 부른다)
      python 1_pick_place.py sim     연습 로봇으로 움직이기 전 시뮬레이션 창(../D7/path_sim.py)을 본다. real은 sim을 붙이지 않아도 Enter 전에 창이 뜬다
      python 1_pick_place.py nooffset   D6 보정(offset.json)이 있어도 빼고 간다. real과 함께 쓸 수 있다(real nooffset). offset.json이 없으면 nooffset 없이도 경고를 내고 보정 없이 간다
- 경로, 검사, 조 설정 4개(SAFE_Z_MM, DOWN_MM, TRAVEL_MM_S, NEAR_MM_S)는 D7 2_move_path.py를 그대로 쓴다
- 사진은 로봇이 홈 포즈에 있을 때 찍으므로(카메라가 손목에 달려 있다) 홈 포즈에서 출발하고 6번 뒤 홈 포즈로 돌아온다(D7과 같다). 로봇이 홈이 아니면 홈으로 돌려놓고 멈춘다
- 실제 장비(real)는 Enter를 받기 전에 화면 속 로봇과 그리퍼가 경로를 구간마다 보여 준다. Space나 →로 다음 구간, 창을 닫으면 Enter를 묻는다. 구간 이름에 DO를 바꾸는 자리가 적혀 있다. 턱이 여닫는 움직임은 그리지 않는다
- 움직이기 전에 DO를 끈다. 지난 실행이 DO를 켠 채 멈췄을 수 있다
- 집는 깊이(gripper_io.py의 GRIP_DEPTH_MM): 비어 있으면 D7처럼 2번·5번이 윗면 + DOWN_MM이라 턱이 물체 위에서 닫힌다(집지 않는다). 숫자면 2번·5번이 윗면 − 깊이다.
  깊이가 물체 높이 − 5 mm보다 깊거나(작업대) JAW_LENGTH_MM 이상이면(턱 받침) 움직이기 전에 멈춘다. 실제 장비(real)은 JAW_LENGTH_MM을 재서 넣기 전에는 윗면 아래로 내려가지 않는다
- 실제 장비(real)에서는 움직이기 전에 세 턱이 내려갈 자리가 비었는지 D5 장면 depth로 본다(grasp_check.py). 집는 높이보다 높은 것이 그 자리에 있으면 멈춘다. 연습은 건너뛴다.
  턱이 닫히는 길에서 옆 물체에 먼저 닿거나 다 닫아도 물체에 닿지 않는 턱이 있어도 멈춘다.
  검사할 때마다 위에서 본 그림을 captures/grasp_check.png에 남긴다
- 이동 중 멈추면 DO를 바꾸지 않는다. 그리퍼가 있으면 공중에서 물체를 떨어뜨리기 때문이다
- D6 offset.json이 있으면 물체 X, Y에 더해 보정한다(D7 apply_offset). 적용 전·후 값을 화면에 내고 로그에 남긴다. 없으면 연습이든 실제 장비(real)든 경고를 내고 보정 없이 간다
- 실제 장비(real)는 Enter를 받은 뒤 base_target.json과 offset.json을 한 번 더 읽는다. 없어졌거나 값이 바뀌었으면 움직이지 않고 멈춘다
- place.json에 by_class가 있으면 물체 클래스 이름으로 놓을 곳을 고른다(D7 choose_place). 이름이 by_class에 없으면 단일 자리를 쓰고 경고한다
- 실행마다 captures/pick_place_log.csv에 한 줄을 더한다: 물체·놓을 곳 자리, 보정 전 자리와 오프셋, 놓은 자리 이름, 예상 시간, DO를 켜고 끈 경유점 번호, 완주 여부
- 실제 장비(real)에서는 프로그램이 직접 재서 같은 줄에 남긴다: 1번 구간, 이동 2~6번, DO 켜진 시간, 홈 복귀 시간(실측). 표의 예상은 거리 ÷ 속도라서 가감속과 홈 복귀, 1번 구간이 빠져 있다
- 연습 그리퍼는 DO를 바꾼 뒤 FAKE_CLOSE_S(gripper_io.py)보다 짧게 기다리면 경고한다. 로그의 wait_ok 열에 남는다
필요: ../D7/2_move_path.py(빈칸 채운 것), ../D7/place.json, ../D6/robot_io.py, ../D6/robot.json, ../D6/base_target.json, ../D6/offset.json(없으면 경고를 내고 보정 없이 간다)
      real이면 ../D5/target.json과 그 안의 장면 depth·마스크, ../D6/intrinsics.json, ../D6/T_base_cam.json
"""

import csv
import importlib
import math
import sys
import time
from collections.abc import Callable
from datetime import datetime
from pathlib import Path

import grasp_check
import gripper_io

D7_DIR = Path("../D7")
if not (D7_DIR / "2_move_path.py").exists():
    raise SystemExit("../D7/2_move_path.py가 없습니다. 먼저 code/D8 폴더로 옮겨(cd code/D8) 실행하세요. 이미 code/D8이면 code/D8을 code/D7 옆에 두세요.")
if any("_" * 4 in line.split("#")[0] for line in (D7_DIR / "2_move_path.py").read_text(encoding="utf-8").splitlines()):
    raise SystemExit("../D7/2_move_path.py에 빈칸(밑줄 4개)이 남아 있습니다. D7 빈칸을 먼저 채우세요.")
sys.path.insert(0, str(D7_DIR))  # D7 2_move_path.py를 고치지 않고 그대로 쓴다
move_path = importlib.import_module("2_move_path")  # 파일 이름이 숫자로 시작해 import 문으로는 못 가져온다
robot_io = move_path.robot_io

PLACE_PATH = D7_DIR / "place.json"
GRIP_AT = 2  # 이 경유점에 도착하면 DO를 켠다 (집는 높이)
RELEASE_AT = 5  # 이 경유점에 도착하면 DO를 끈다 (놓는 높이)
DROP_NOTICE_MM = 10.0  # 놓을 곳 높이가 물체 윗면보다 이만큼 넘게 높으면 떨어뜨릴 수 있다고 알린다
PICK_LOG = Path("captures/pick_place_log.csv")
OFFSET_PATH = Path("../D6/offset.json")


def write_pick_log(row: dict) -> None:
    """실행마다 한 줄을 더한다. 열이 모자란 옛 파일이면 빈 칸을 채워 머리글을 새로 맞춘다."""
    PICK_LOG.parent.mkdir(exist_ok=True)
    header = list(row)
    rows, mode = [row], "w"
    if PICK_LOG.exists():
        with PICK_LOG.open(encoding="utf-8", newline="") as f:
            reader = csv.DictReader(f)
            if reader.fieldnames == header:
                mode = "a"
            else:
                rows = [*reader, row]
    with PICK_LOG.open(mode, newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=header, restval="")
        if mode == "w":
            w.writeheader()
        w.writerows(rows)


class Timing:
    """이동과 DO 시각을 직접 재서 로그 열로 만든다. 연습 로봇은 바로 도착하므로 실제 장비(real)에서만 값을 남긴다."""

    def __init__(self) -> None:
        self.legs: list[float] = []  # 경유점 1~6번으로 가는 데 걸린 시간(s)
        self.on_at: float | None = None  # DO를 켜는 호출이 끝난 시각
        self.off_at: float | None = None  # DO를 끄는 호출이 끝난 시각
        self.home_s: float | None = None  # 6번 뒤 홈 포즈로 돌아오는 데 걸린 시간(s)

    def mark_do(self, turned_on: bool) -> None:
        if turned_on:
            self.on_at = time.monotonic()
        else:
            self.off_at = time.monotonic()

    def do_on_s(self) -> float | None:
        """켠 호출이 끝난 때부터 끈 호출이 끝난 때까지. 둘 다 있고 순서가 맞을 때만."""
        if self.on_at is None or self.off_at is None or self.off_at <= self.on_at:
            return None
        return self.off_at - self.on_at

    def columns(self, real: bool, first_leg_s: float | None) -> dict:
        """로그에 더할 열. 재지 못한 값은 빈 칸이다."""

        def cell(v: float | None) -> float | str:
            return "" if v is None else round(v, 2)

        full = real and len(self.legs) == 6  # 경유점 6개를 모두 지났을 때만 이동 합계가 뜻이 있다
        return {
            "expected_first_leg_s": cell(first_leg_s),
            "actual_first_leg_s": cell(self.legs[0]) if real and self.legs else "",
            "actual_total_s": cell(sum(self.legs[1:])) if full else "",
            "actual_do_on_s": cell(self.do_on_s()) if real else "",
            "home_return_s": cell(self.home_s) if real else "",
        }

    def report(self, expected_total_s: float, do_on_s: float) -> None:
        move_s, on_s = sum(self.legs[1:]), self.do_on_s()
        on_text = "—" if on_s is None else f"{on_s:.1f} s (예상 {do_on_s:.1f} s, {on_s - do_on_s:+.1f} s)"
        print(f"실측: 이동 2~6번 {move_s:.1f} s (경로 표 예상 {expected_total_s:.1f} s, {move_s - expected_total_s:+.1f} s)  DO 켜진 시간 {on_text}  홈 복귀 {self.home_s:.1f} s")


def leg_line(n: int, name: str, leg_s: float, planned_s: float | None) -> str:
    """실제 장비 이동 한 줄. 예상(거리 ÷ 속도)이 있으면 차이도 보인다."""
    plan = "" if planned_s is None else f" (예상 {planned_s:.1f} s, {leg_s - planned_s:+.1f} s)"
    return f"  {n} {name} 도착 {leg_s:.1f} s{plan}"


def wait_settled(gripper: gripper_io.Gripper) -> bool:
    """DO를 바꾼 뒤 GRIP_WAIT_S 기다리고, 그 시간이 그리퍼가 다 닫히거나 열리기에 충분했는지 돌려준다."""
    time.sleep(gripper_io.GRIP_WAIT_S)
    ok = gripper.settled(gripper_io.GRIP_WAIT_S)
    if not ok:
        print(f"경고: DO를 바꾼 뒤 {gripper_io.GRIP_WAIT_S:g} s만 기다렸다. 연습 그리퍼는 다 닫히거나 열리는 데 {gripper_io.FAKE_CLOSE_S:g} s가 걸린다고 가정했다. 그리퍼가 있으면 다 닫히기 전에 움직인다")
    return ok


def read_offset(real: bool) -> dict | None:
    """D6가 잰 평균 오차 offset.json. 없으면 None(경고를 내고 보정 없이 간다). 실제 장비 실행에 연습 offset은 쓰지 않는다."""
    if not OFFSET_PATH.exists():  # D6 1_save_home.py real이 T_base_cam.json을 새로 저장하면 옛 offset.json을 지운다
        hint = " 보정하려면 D6에서 5회 측정 뒤 python 5_make_offset.py를 실행하세요." if real else ""
        print(f"경고: ../D6/offset.json이 없어 보정 없이(dx 0, dy 0) 갑니다.{hint}")
        return None
    offset = move_path.read_json(OFFSET_PATH, "D6에서 오프셋을 다시 만드세요.")
    if real and offset.get("practice") is not False:
        raise SystemExit("../D6/offset.json이 연습 값입니다. 실제 로봇으로 D6에서 잰 offset.json으로 바꾸세요.")
    return offset


def check_unchanged(raw: dict, offset: dict | None, nooffset: bool) -> None:
    """처음에 읽은 base_target.json과 offset.json을 다시 읽어, 없어졌거나 값이 바뀌었으면 멈춘다.

    로봇 연결과 Enter를 기다리는 사이에 D6 1_save_home.py real을 실행하면 두 파일을 지운다. 그 전에 만든 경로로 움직이지 않게 한다.
    """
    stopped = "아무 경유점으로도 움직이지 않았고 DO도 바꾸지 않았습니다."
    try:
        same = move_path.read_json(move_path.BASE_PATH, "D6 2_to_base.py를 먼저 실행하세요.") == raw and (nooffset or read_offset(True) == offset)
    except SystemExit as e:
        raise SystemExit(f"{e}\n실행을 시작한 뒤 파일이 없어졌거나 바뀌었습니다. {stopped}") from None
    if not same:
        raise SystemExit(f"실행을 시작한 뒤 ../D6/base_target.json이나 ../D6/offset.json이 바뀌었습니다. {stopped} D5 촬영부터 다시 실행하세요.")


def choose_spot(place: dict, name: str) -> tuple[dict, str]:
    """물체 이름에 맞는 놓을 곳과 그 이름. by_class에 없으면 단일 자리(이름 "single")."""
    by_class = place.get("by_class", {})
    spot = move_path.choose_place(place, name)
    if by_class and name not in by_class:
        print(f"경고: place.json by_class에 '{name}'이 없어 단일 자리를 쓴다 (by_class 이름: {', '.join(by_class)})")
    return spot, name if name in by_class else "single"


def lower_for_grip(path: list[tuple], raw: dict, target: dict, place: dict, real: bool) -> list[tuple]:
    """gripper_io.py의 GRIP_DEPTH_MM이 숫자면 2번·5번을 윗면 아래로 내린 경로를 돌려준다. 비어 있으면 그대로다(윗면 위 DOWN_MM에서 닫는다)."""
    if not real:
        print(f"연습 실행: 집는 깊이는 실제 장비(real)에서만 씁니다. 윗면 위 {move_path.DOWN_MM:g} mm에서 닫습니다.")
        return path
    name = target["name"]
    depth = grasp_check.checked_depth(gripper_io.grip_depth(name, gripper_io.GRIP_DEPTH_MM), raw.get("height_mm"), gripper_io.JAW_LENGTH_MM, real)
    if gripper_io.GRIP_DEPTH_BY_CLASS and name not in gripper_io.GRIP_DEPTH_BY_CLASS:  # 이름을 잘못 적으면 다른 물체의 깊이로 집는다
        print(f"경고: GRIP_DEPTH_BY_CLASS에 물체 이름 '{name}'이 없어 GRIP_DEPTH_MM을 씁니다.")
    if depth is None:
        print(f"집는 깊이 없음: gripper_io.py의 GRIP_DEPTH_MM이 비어 있어 윗면 위 {move_path.DOWN_MM:g} mm에서 닫습니다. 물체를 집지 않습니다.")
        return path
    print(f"집는 깊이 {depth:g} mm ('{name}', 물체 높이 {raw['height_mm']:g} mm): 2번과 5번에서 손가락 끝이 윗면 아래 {depth:g} mm까지 내려갑니다.")
    place_top = grasp_check.release_top(target["z_mm"], place["z_mm"])
    if place_top > place["z_mm"]:
        print(f"놓는 높이: place.json의 놓을 곳 윗면 Z {place['z_mm']:.1f} mm가 이 물체 윗면보다 낮아 {place_top:.1f} mm로 올렸습니다. 물체를 작업대에 누르지 않기 위해서입니다.")
    elif place_top - target["z_mm"] > DROP_NOTICE_MM:
        print(f"경고: 놓을 곳 윗면 Z가 이 물체 윗면보다 {place_top - target['z_mm']:.0f} mm 높습니다. 받침 위가 아니면 그만큼 위에서 떨어뜨립니다. 이 물체를 놓을 곳에 두고 D7에서 python 1_save_place.py class로 다시 저장하세요.")
    return grasp_check.lower_to_depth(path, {GRIP_AT: target["z_mm"], RELEASE_AT: place_top}, depth)


def parse_args(args: list[str]) -> tuple[bool, bool, bool]:
    """인자를 (real, nooffset, sim)으로 푼다. 순서 없이 쓴다."""
    if set(args) - {"real", "nooffset", "sim"} or len(args) != len(set(args)):
        raise SystemExit(f"'{' '.join(args)}'는 쓸 수 없다. 연습은 인자 없이 python 1_pick_place.py, 실제 장비는 real, D6 보정을 빼고 가려면 nooffset(real nooffset), 연습에서 시뮬레이션 창을 보려면 sim을 붙인다")
    return "real" in args, "nooffset" in args, "sim" in args


def load_inputs(real: bool, nooffset: bool) -> tuple[dict, dict | None, dict, dict, robot_io.Limits]:
    """파일을 읽어 (보정 전 물체 자리, 오프셋, 보정한 물체 자리, place.json 내용, 로봇 한계)를 돌려준다."""
    target = move_path.read_json(move_path.BASE_PATH, "D6 2_to_base.py를 먼저 실행하세요.")
    place = move_path.read_json(PLACE_PATH, "D7 폴더에서 0_make_sample.py(연습)나 1_save_place.py(실제 장비)를 먼저 실행하세요.")
    if not move_path.ROBOT_PATH.exists():
        raise SystemExit("../D6/robot.json이 없습니다. D6 폴더에서 0_make_sample.py를 실행하거나 강사의 파일을 받으세요.")
    limits = robot_io.load_limits(move_path.ROBOT_PATH)
    if real and limits.travel_z_mm is not None:
        move_path.SAFE_Z_MM = limits.travel_z_mm
        print(f"이동 높이: robot.json의 travel_z_mm {limits.travel_z_mm:g} mm")
    if real:
        for path, data in ((move_path.BASE_PATH, target), (PLACE_PATH, place)):
            if data.get("practice") is not False:
                raise SystemExit(f"{path.as_posix()}이 연습 파일입니다. 실제 장비로 다시 만드세요.")
    raw = target
    offset = None if nooffset else read_offset(real)
    if nooffset:
        print("오프셋: nooffset으로 실행해 보정하지 않는다")
    target = move_path.apply_offset(raw, offset)  # offset이 None이면 그대로
    dx, dy = (target["x_mm"] - raw["x_mm"], target["y_mm"] - raw["y_mm"])
    if offset is not None:
        print(f"오프셋 적용: dx {dx:+.1f} dy {dy:+.1f} mm  X {raw['x_mm']:.1f} → {target['x_mm']:.1f}  Y {raw['y_mm']:.1f} → {target['y_mm']:.1f}")
    return raw, offset, target, place, limits


def pick_spot(place: dict, target: dict) -> tuple[dict, str]:
    """물체 이름으로 놓을 곳을 고르고 화면에 낸다. 물체와 같은 자리이거나 윗면이 너무 높으면 멈춘다. (놓을 곳, 자리 이름)을 돌려준다."""
    place, spot_name = choose_spot(place, target["name"])
    label = "단일 자리 (place.json)" if spot_name == "single" else f"{spot_name} 자리 (place.json by_class)"
    print(f"놓을 곳: {label}  X {place['x_mm']:.1f}  Y {place['y_mm']:.1f}")
    if math.dist((target["x_mm"], target["y_mm"]), (place["x_mm"], place["y_mm"])) < move_path.SAME_SPOT_MM:
        raise SystemExit("물체와 놓을 곳이 같은 자리입니다. 물체를 집을 자리에 두고 다시 실행하세요. 연습 장면에서 멈췄으면 다른 장면 번호로 실행합니다(예: python 2_run_all.py 1).")
    for label, spot in (("물체", target), ("놓을 곳", place)):
        if spot["z_mm"] + move_path.DOWN_MM >= move_path.SAFE_Z_MM:
            raise SystemExit(f"{label} 윗면 Z {spot['z_mm']:.1f} mm + DOWN_MM이 SAFE_Z_MM {move_path.SAFE_Z_MM:.0f} mm 이상입니다.")
    return place, spot_name


def checked_path(raw: dict, target: dict, place: dict, limits: robot_io.Limits, real: bool) -> list[tuple]:
    """경로를 만들어 화면에 내고 검사한다. 실제 장비(real)는 세 턱이 내려갈 자리까지 본다. 로봇에 접속하지 않는다."""
    path = move_path.grip_path(target, place, limits)  # 1~3번은 물체 각도에 맞춰 손목을 돌리고, 4~6번은 되돌린다
    path = lower_for_grip(path, raw, target, place, real)
    grip_rz, home_rz = path[0][1].rotation_deg[2], limits.tool_rotation_deg[2]
    print(f"손목 자세: 집을 때(1~3번) rz {grip_rz:.1f}° ({grip_rz - home_rz:+.1f}°), 놓을 때(4~6번) rz {home_rz:.1f}°")
    print(f"경로: {target['name']} → 놓을 곳  (DO: {GRIP_AT}번 {path[GRIP_AT - 1][0]}에서 켬, {RELEASE_AT}번 {path[RELEASE_AT - 1][0]}에서 끔)")
    move_path.print_path(path)
    try:
        move_path.check_path(path, limits)
    except robot_io.SafetyError as e:
        raise SystemExit(f"안전 검사: {e} 아무 경유점으로도 움직이지 않았습니다.") from None
    move_path.print_passed(path, limits)
    if real:
        grip = path[GRIP_AT - 1][1]  # 집는 높이의 자세. 턱 자리는 보정 전 물체 자리(raw)에서 본다: 사진 속 점들과 같은 좌표다
        jaw0_deg = grip.rotation_deg[2] + move_path.JAW_OFFSET_FROM_TOOL_X_DEG
        print(grasp_check.check(Path(".."), raw["x_mm"], raw["y_mm"], grip.z_mm, jaw0_deg, gripper_io.JAW_OPEN_DIAMETER_MM, gripper_io.JAW_THICK_MM, gripper_io.JAW_WIDTH_MM, gripper_io.JAW_CLOSED_DIAMETER_MM))
    else:
        print("연습 실행: 집기 전 검사(세 턱이 내려갈 자리)는 건너뜁니다. 실제 장비 실행(real)에서만 D5 장면 depth로 봅니다.")
    return path


class Progress:
    """동작이 어디까지 갔는지 적어 둔다. 멈췄을 때의 안내와 로그 한 줄에 쓴다."""

    def __init__(self) -> None:
        self.timing = Timing()
        self.wait_ok = True  # DO를 바꾼 뒤 기다린 시간이 그리퍼가 다 닫히거나 열리기에 충분했는가
        self.do_on = False
        self.do_changing = False  # grip()이나 release()를 부른 뒤 아직 끝나지 않았는가. DO 여러 개를 차례로 바꾸므로 이때 멈추면 일부만 바뀌었을 수 있다
        self.on_n = self.off_n = 0  # DO를 켠 / 끈 경유점 번호. 아직 안 바꿨으면 0
        self.done = False
        self.started = False  # 첫 이동을 시작했는가. 시작 전에 멈춘 실행(경로 검사 실패 등)은 로그에 남기지 않는다
        self.where = "로봇 연결"  # 멈춘 곳을 알려 주는 말


def move_all(run: Progress, robot: robot_io.Robot, gripper: gripper_io.Gripper, limits: robot_io.Limits, path: list[tuple], planned: list[float | None], real: bool) -> None:
    """경유점 6개를 차례로 지나며 GRIP_AT, RELEASE_AT에 도착하면 DO를 바꾼다."""
    do_steps = {GRIP_AT: (gripper.grip, True), RELEASE_AT: (gripper.release, False)}  # 도착하면 부를 메서드, 부른 뒤 DO 상태
    for n, (name, pose, speed) in enumerate(path, 1):
        run.where = f"경유점 {n}({name})로 가는 중"
        start = time.monotonic()
        robot_io.move_to(robot, limits, pose, speed, xy_free=n >= move_path.PLACE_FROM)
        run.timing.legs.append(time.monotonic() - start)
        if real:
            print(leg_line(n, name, run.timing.legs[-1], planned[n - 1]))
        if n in do_steps:
            switch, after = do_steps[n]
            run.where = f"경유점 {n}({name})에서 DO를 바꾸는 중"
            run.do_changing = True
            switch()
            run.do_changing = False
            run.timing.mark_do(after)
            run.do_on = after
            run.on_n, run.off_n = (n, run.off_n) if after else (run.on_n, n)
            run.wait_ok = wait_settled(gripper) and run.wait_ok


def stop_message(e: robot_io.SafetyError, run: Progress) -> str:
    """안전 검사로 멈췄을 때 화면에 낼 말. DO를 바꾸던 중, 첫 이동 전, 첫 이동 후가 다르다."""
    if run.do_changing:
        lift = "끝단을 SAFE_Z_MM 높이로 올린 뒤 " if run.started else ""
        return (
            f"안전 검사: {e}\n강사가 펜던트 I/O 화면에서 GRIPPER_DOS의 DO 네 개를 확인해 켜진 것을 끕니다. 그리퍼가 물체를 잡고 있으면 끝단이 낮은 곳에 있을 때 열기 DO를 켜서 놓고 물체를 치웁니다. 그다음 {lift}처음부터 다시 실행합니다.\n"
            f"{run.where}에 멈췄습니다. DO 네 개 중 일부만 바뀌었을 수 있어 지금 DO 상태를 알 수 없습니다. 다음 동작으로 가지 않습니다."
        )
    if not run.started:  # 첫 이동 전에 멈췄다. DO도 바꾸지 않았다
        again = "위 안내대로 한 뒤 D5 촬영부터 다시 실행합니다" if run.where == "홈 포즈 확인" else "원인을 해결한 뒤 다시 실행합니다"
        return f"안전 검사: {e}\n{run.where}에서 멈췄습니다. 첫 이동 전이라 DO는 바뀌지 않았습니다. {again}."
    state = "DO가 켜진 채" if run.do_on else "DO가 꺼진 채"
    # 켜진 채면 물체를 잡고 있다. 그대로 다시 실행하면 시작할 때 홈 포즈에서 그리퍼를 열어 물체가 떨어진다
    todo = "끝단을 놓을 곳이나 작업대 위 낮은 곳으로 옮기고, I/O 화면에서 그리퍼 DO 네 개를 모두 끈 다음 열기 DO를 켜서 그리퍼를 엽니다(닫기 DO만 끄는 것으로는 열리지 않습니다). 물체를 치우고 끝단을 SAFE_Z_MM 높이로 올린 뒤" if run.do_on else "끝단을 SAFE_Z_MM 높이로 올린 뒤"
    return (
        f"안전 검사: {e}\n강사가 펜던트로 {todo} 처음부터 다시 실행합니다.\n"
        f"{run.where}에 {state} 멈췄습니다. 다음 동작으로 가지 않고 DO도 바꾸지 않습니다."
    )


def show_simulation(robot, real: bool, limits: robot_io.Limits, path: list[tuple], tops: list[tuple]) -> None:
    """움직이기 전에 화면 속 로봇으로 경로를 구간마다 보여 준다(D7 path_sim.py). 구간 이름에 DO를 바꾸는 자리를 적는다."""
    marks = {GRIP_AT: " [도착하면 DO 켬]", RELEASE_AT: " [도착하면 DO 끔]"}
    move_path.show_simulation(robot, real, limits, [(name + marks.get(n, ""), pose, speed) for n, (name, pose, speed) in enumerate(path, 1)], tops)


def run_path(run: Progress, real: bool, limits: robot_io.Limits, path: list[tuple], planned: list[float | None], recheck: Callable[[], None], tops: list[tuple] | None = None, name: str | None = None) -> None:
    """로봇과 그리퍼에 연결해 경로를 한 번 돌고 홈 포즈로 돌아온다. 멈춰도 연결은 닫는다.

    recheck는 실제 장비에서 Enter를 받은 뒤 부른다(입력 파일이 그대로인지 다시 본다).
    tops(물체 윗면과 놓을 곳 윗면)를 주면 움직이기 전에 시뮬레이션 창을 먼저 보여 준다.
    name(집을 물체 이름)은 그리퍼가 닫을 때 쓸 파지 위치 번호를 고르는 데 쓴다(gripper_io.GRIP_PRESET_BY_CLASS).
    """
    robot = None
    gripper = None
    try:
        robot = robot_io.connect(real, limits)  # 실제 장비면 펜던트 브리지 스크립트가 접속할 때까지 기다린다
        run.where = "그리퍼 연결"
        gripper = gripper_io.connect_gripper(real, limits, robot, name)
        if tops is not None:
            run.where = "움직이기 전 시뮬레이션"
            show_simulation(robot, real, limits, path, tops)
        run.where = "홈 포즈 확인"
        if real:
            input("위 경로를 확인했고, 비상정지 버튼 옆에 한 사람이 서 있고 로봇 주변이 비었으면 Enter > ")
            recheck()
        robot_io.require_home(robot, limits)  # 사진을 찍은 홈 포즈에서 출발한다. 아니면 홈으로 돌려놓고 멈춘다
        run.where, run.do_changing = "시작 전 그리퍼 열기", True
        gripper.release()  # 시작 전에 끈다
        run.do_changing = False
        run.started = True
        move_all(run, robot, gripper, limits, path, planned, real)
        run.where = "홈 포즈로 돌아오는 중"
        start = time.monotonic()
        robot_io.move_home(robot, limits, xy_free=True)  # 6번 뒤 관절 이동으로 홈 포즈에 돌아온다. 6번(놓을 곳 위)은 작업 범위 X, Y 밖일 수 있다
        run.timing.home_s = time.monotonic() - start
        run.done = True
    except robot_io.SafetyError as e:
        raise SystemExit(stop_message(e, run)) from None
    finally:
        if gripper is not None:
            gripper.disconnect()
        if robot is not None:
            robot.close()


def main() -> None:
    real, nooffset, sim = parse_args(sys.argv[1:])
    raw, offset, target, place, limits = load_inputs(real, nooffset)
    place, spot_name = pick_spot(place, target)
    path = checked_path(raw, target, place, limits, real)

    seconds = [s for s in move_path.segment_seconds(path) if s is not None]  # 2~6번 예상 시간
    do_on_s = round(sum(seconds[1:4]) + gripper_io.GRIP_WAIT_S, 1)  # DO가 켜져 있을 예상 시간 = 3번+4번+5번 예상 + GRIP_WAIT_S
    home = limits.home_pose
    first_leg_s = None if home is None else math.dist((home.x_mm, home.y_mm, home.z_mm), (path[0][1].x_mm, path[0][1].y_mm, path[0][1].z_mm)) / path[0][2]
    if first_leg_s is not None:
        print(f"1번 구간 (홈 포즈 → 물체 위): 예상 {first_leg_s:.1f} s (위 합계에 없다)")
    planned = [first_leg_s, *seconds]  # 경유점 1~6번으로 가는 예상 시간
    run = Progress()
    try:
        tops = [(spot["x_mm"], spot["y_mm"], spot["z_mm"]) for spot in (target, place)] if real or sim else None  # 실제 장비는 늘 보여 준다
        run_path(run, real, limits, path, planned, lambda: check_unchanged(raw, offset, nooffset), tops, target["name"])
    finally:
        if run.started:
            write_pick_log(
                {
                    "time": datetime.now().strftime("%Y-%m-%d %H:%M:%S"),
                    "mode": "real" if real else "practice",
                    "object_x_mm": round(target["x_mm"], 3),
                    "object_y_mm": round(target["y_mm"], 3),
                    "grip_z_mm": round(path[1][1].z_mm, 3),
                    "place_x_mm": place["x_mm"],
                    "place_y_mm": place["y_mm"],
                    "expected_total_s": round(sum(seconds), 1),
                    "expected_do_on_s": do_on_s,
                    "do_on_waypoint": run.on_n,
                    "do_off_waypoint": run.off_n,
                    "completed": str(run.done).lower(),
                    "object_name": target["name"],
                    "raw_x_mm": raw["x_mm"],
                    "raw_y_mm": raw["y_mm"],
                    "offset_dx_mm": round(target["x_mm"] - raw["x_mm"], 3),
                    "offset_dy_mm": round(target["y_mm"] - raw["y_mm"], 3),
                    "place_spot": spot_name,
                    "wait_ok": str(run.wait_ok).lower(),
                    "grip_wait_s": gripper_io.GRIP_WAIT_S,
                    **run.timing.columns(real, first_leg_s),
                }
            )
    if real:
        run.timing.report(sum(seconds), do_on_s)
    print(f"완주: 경유점 6개를 모두 지났고, DO를 {GRIP_AT}번에서 켜고 {RELEASE_AT}번에서 껐습니다.")
    print(f"기록: 2번 Z {path[1][1].z_mm:.1f} mm, DO가 켜져 있을 예상 {do_on_s:.1f} s")


if __name__ == "__main__":
    main()
