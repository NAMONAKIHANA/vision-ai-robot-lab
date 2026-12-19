"""D6 제출 확인 — 오늘 낼 파일이 있는지 보고, 자로 잰 값을 넣는다.

실행: python submit.py
- 아래 변수에 직접 잰 값(mm)을 숫자로 넣는다. 나머지는 스크립트가 저장한 파일을 읽는다. 카메라와 로봇은 쓰지 않는다.
- 실습마다 항목이 「통과」인지 본다. 마지막 줄이 「모두 통과」면 강사에게 보여 준다.
- 연습(`sample`)으로 만든 파일과 연습 로봇 이동은 세지 않는다.
"""

import csv
import json
import math
from pathlib import Path

# 실습 4: 5회 오차(mm). 끝단 바로 아래 위치 − 물체 중심 + 표시를 자로 잰다. 부호는 작업대의 베이스 +X, +Y 화살표 기준.
# 회 순서대로 5개씩 넣는다. 예: [4.5, 5.0, 3.8, 6.1, 4.9]
ERROR_DX_MM = [None, None, None, None, None]
ERROR_DY_MM = [None, None, None, None, None]
# 실습 4: 2단계 통과 기준. 5회 모두 거리가 몇 mm 이내여야 하는지, 강사가 칠판에 적은 값(mm)
PASS_LIMIT_MM = None
# 실습 4: 5회 각각 끝단 아래에서 물체 윗면까지 높이(mm). 줄자를 세워 잰다. 띄우는 높이 CLEARANCE_MM(100)과 같아야 한다. 예: [101.0, 99.5, 100.5, 99.0, 100.0]
HEIGHT_RULER_MM = [None, None, None, None, None]
# 실습 4: 5회째 자리 그대로 「python 3_move_above.py real repeat」 3번. 회마다 ΔX, ΔY(mm)
REPEAT_DX_MM = [None, None, None]
REPEAT_DY_MM = [None, None, None]
# 실습 4: 5회째 자리 그대로 「python 3_move_above.py real low」 2번(띄우는 높이 50 mm). 회마다 ΔX, ΔY(mm)
LOW_DX_MM = [None, None]
LOW_DY_MM = [None, None]
# 실습 5: 물체를 회 1, 2, 3의 자리에 다시 놓고 「python 3_move_above.py real offset」 3번. 회마다 ΔX, ΔY(mm)
OFFSET_DX_MM = [None, None, None]
OFFSET_DY_MM = [None, None, None]

CAP = Path("captures")
MAX_ABS_MM = 3000.0  # 베이스 좌표가 이보다 크면 잘못 옮겨 적은 것으로 본다
MAX_ERROR_MM = 200.0  # 자로 잰 ΔX, ΔY가 이보다 크면 잘못 옮겨 적은 것으로 본다
CLEARANCE_MM = 100.0  # 3_move_above.py의 띄우는 높이 기본값
HEIGHT_WARN_MM = 3  # 줄자 높이가 띄우는 높이와 평균 이만큼 다르면 다시 재라고 알린다 (통과 여부는 바꾸지 않는다)
missing = []


def check(label, ok, detail="", fail="없음", passed="통과"):
    """항목 하나를 출력하고, 통과가 아니면 남은 항목에 넣는다."""
    print(f"  {passed if ok else fail}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        missing.append(label)


def is_num(value, low=-math.inf, high=math.inf):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and math.isfinite(value) and low <= value <= high


def read_csv(path):
    """csv를 줄 목록으로 읽는다. 없거나 깨져 있으면 빈 목록."""
    try:
        with path.open(encoding="utf-8", newline="") as f:
            return [r for r in csv.DictReader(f) if isinstance(r, dict)]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def read_json(path):
    """json을 읽는다. 파일이 없으면 None, 깨져 있거나 객체가 아니면 빈 dict."""
    path = Path(path)
    if not path.exists():
        return None
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, UnicodeDecodeError, json.JSONDecodeError):
        return {}
    return data if isinstance(data, dict) else {}


def cell(row, key):
    """csv 칸을 숫자로. 비었거나 숫자가 아니면 None."""
    try:
        value = float(row.get(key))
    except (TypeError, ValueError):
        return None
    return value if math.isfinite(value) else None


def moves(kind):
    """move_log.csv의 실제 장비 이동 중 종류가 kind인 줄. trial은 종류 칸이 비어 있는 줄도 센다. 연습 로봇 줄은 뺀다."""
    return [r for r in read_csv(CAP / "move_log.csv") if r.get("mode") == "real" and (r.get("kind") or "trial") == kind]


def list_detail(values, n, low, high, name, fix):
    """손으로 넣은 값 목록 검사. (상태, 설명)을 돌려준다. 상태는 None이면 통과."""
    if not isinstance(values, (list, tuple)) or len(values) != n:
        return "없음", f"{name}에 숫자 {n}개를 회 순서대로 넣는다. {fix}"
    empty = [i + 1 for i, v in enumerate(values) if v is None]
    if empty:
        return "없음", f"{name}의 {', '.join(map(str, empty))}번째가 비어 있다(None). {fix}"
    bad = [i + 1 for i, v in enumerate(values) if not is_num(v, low, high)]
    if bad:
        return "범위 밖", f"{name}의 {', '.join(map(str, bad))}번째가 숫자가 아니거나 {low:g}~{high:g} mm 밖이다. mm 단위로 다시 잰다"
    return None, ""


def check_hand_pairs(label, dx, dy, n, fix):
    """ΔX, ΔY 목록 한 쌍을 검사하고 회별 거리를 돌려준다. 통과하지 못하면 빈 목록."""
    name_x, name_y = (w.strip(",") for w in label.split()[:2])
    state_x, detail_x = list_detail(dx, n, -MAX_ERROR_MM, MAX_ERROR_MM, name_x, fix)
    state_y, detail_y = list_detail(dy, n, -MAX_ERROR_MM, MAX_ERROR_MM, name_y, fix)
    state = state_x or state_y
    if state:
        check(label, False, detail_x or detail_y, fail=state)
        return []
    dist = [math.hypot(a, b) for a, b in zip(dx, dy)]
    check(label, True, "회별 거리 " + ", ".join(f"{d:.1f}" for d in dist) + f" mm, 평균 {sum(dist) / n:.1f} mm")
    return dist


def matrix_ok(value):
    return isinstance(value, list) and len(value) == 4 and all(isinstance(r, list) and len(r) == 4 and all(is_num(v) for v in r) for r in value)


def check_group_file(name, hint, keys=(), matrix=None, setup=None):
    """조 파일 하나: 있고, practice가 false이고, 키 값이 숫자이거나(keys) 4×4 행렬이고(matrix), 보정 방식이 맞다(setup)."""
    data = read_json(name)
    if data is None:
        return check(name, False, f"없다. {hint}")
    if not data:
        return check(name, False, f"비어 있거나 깨져 있다. 지우고 다시 만든다. {hint}")
    if data.get("practice") is not False:
        return check(name, False, f"연습 파일이라 세지 않는다(practice가 false가 아님). {hint}")
    if matrix and not matrix_ok(data.get(matrix)):
        return check(name, False, f"{matrix}가 4×4 숫자 행렬이 아니다. {hint}", fail="범위 밖")
    if setup and data.get("setup") not in (setup, "eye_in_hand"):  # eye_in_hand: 고정 카메라 설치 전 손목 카메라로 만든 파일
        return check(name, False, f"보정 방식(setup)이 {setup}도 eye_in_hand도 아니다. {hint}", fail="범위 밖")
    if setup and not (isinstance(data.get("date"), str) and data["date"].strip()):
        return check(name, False, f"보정 날짜(date)가 없다. D9 점검(M5)에서 막힌다. {hint}", fail="범위 밖")
    bad = [k for k in keys if not is_num(data.get(k), 1e-6, 1e5)]
    if bad:
        return check(name, False, f"{', '.join(bad)}가 숫자가 아니거나 0 이하다. {hint}", fail="범위 밖")
    check(name, True, "실제 장비 값(practice false)")


def robot_gap(data):
    """robot.json에서 비었거나 숫자가 아닌 안전값 이름. 모두 채워져 있으면 빈 문자열."""
    area = data.get("workspace_mm")
    area = area if isinstance(area, dict) else {}
    for axis in ("x", "y", "z"):
        pair = area.get(axis)
        if not (isinstance(pair, list) and len(pair) == 2 and all(is_num(v) for v in pair)):
            return f"workspace_mm.{axis}"
    for key in ("z_min_mm", "speed_max_mm_s", "timeout_s"):
        if not is_num(data.get(key)):
            return key
    tool = data.get("tool_rotation_deg")
    if not (isinstance(tool, list) and len(tool) == 3 and all(is_num(v) for v in tool)):
        return "tool_rotation_deg"
    return "" if data.get("ip") else "ip"


def check_robot_json():
    hint = "code/D6에서 python 1_save_home.py real을 다시 실행한다(실습 1 순서 4)"
    data = read_json("robot.json")
    if data is None:
        return check("robot.json", False, f"없다. {hint}")
    if not data:
        return check("robot.json", False, f"비어 있거나 깨져 있다. {hint}")
    if data.get("practice") is not False:
        return check("robot.json", False, f"연습 파일이라 세지 않는다(practice가 false가 아님). {hint}")
    gap = robot_gap(data)
    if gap:
        return check("robot.json", False, f"{gap}가 비어 있거나 숫자가 아니다. 값을 추측해 넣지 말고 {hint}")
    check("robot.json", True, "실제 장비 값(practice false)")
    joints, pose = data.get("home_joints_deg"), data.get("home_tool_pose")
    ok = all(isinstance(v, list) and len(v) == 6 and all(is_num(a, -1000, 1000) for a in v) for v in (joints, pose))
    check("robot.json의 홈 포즈 (home_joints_deg, home_tool_pose 6개씩)", ok, "" if ok else "로봇이 홈 포즈에 서 있을 때 python 1_save_home.py real로 저장한다. robot.json을 다시 받았으면 홈 포즈가 지워졌으니 다시 저장한다")


def lab1():
    print("실습 1. 내부 파라미터 저장하고 빈칸 1 채우기")
    check_group_file("intrinsics.json", "카메라 노트북 한 대가 python 1_save_intrinsics.py로 만들어 조원에게 나눈다", keys=("fx", "fy", "cx", "cy"))
    check_robot_json()
    check_group_file("T_base_cam.json", "python 0_handeye.py real로 eye_in_hand.json을 만든 뒤 python 1_save_home.py real로 만든다(실습 1 순서 4). 고정 카메라면 D9 앱 「카메라 보정」 탭으로 만든다", matrix="T_base_cam", setup="eye_to_hand")


def check_base_target():
    data = read_json("base_target.json")
    hint = "실제 장비 값으로 python 2_to_base.py를 실행한다. 연습(sample)으로 만든 파일은 세지 않는다"
    if data is None:
        return check("base_target.json", False, f"없다. {hint}. D5 2_pick_target.py가 만든 ../D5/target.json이 먼저 있어야 한다")
    if data.get("practice") is not False:
        return check("base_target.json", False, f"연습 파일로 계산한 값이라 세지 않는다(practice가 false가 아님). {hint}")
    xyz = [data.get(k) for k in ("x_mm", "y_mm", "z_mm")]
    if not all(is_num(v, -MAX_ABS_MM, MAX_ABS_MM) for v in xyz):
        return check("base_target.json", False, "x_mm, y_mm, z_mm가 숫자가 아니거나 너무 크다. python 2_to_base.py를 다시 실행한다", fail="범위 밖")
    check("base_target.json (실제 장비 값)", True, f"베이스 X {xyz[0]:.1f}  Y {xyz[1]:.1f}  Z {xyz[2]:.1f} mm")


def find_check_moves(rows):
    """base_log.csv에서 「옮기기 전 → +X 50 mm → +Y 50 mm」로 보이는 이어진 세 줄. 없으면 None."""
    pts = [(cell(r, "x_mm"), cell(r, "y_mm")) for r in rows]
    for i in range(len(pts) - 2):
        if any(v is None for p in pts[i:i + 3] for v in p):
            continue
        (x0, y0), (x1, y1), (x2, y2) = pts[i:i + 3]
        if 30 <= x1 - x0 <= 70 and abs(y1 - y0) <= 20 and 30 <= y2 - y1 <= 70 and abs(x2 - x1) <= 20:
            return (x1 - x0, y1 - y0), (x2 - x1, y2 - y1)
    return None


def lab2():
    print("실습 2. 빈칸 2 채우고 검산하기")
    check_base_target()
    rows = [r for r in read_csv(CAP / "base_log.csv") if r.get("practice") == "False"]
    detail = f"지금 {len(rows)}줄. 물체를 옮기기 전, +X 50 mm, +Y 50 mm에서 각각 D5 → python 2_to_base.py를 실행해 세 줄을 만든다. 연습(sample) 줄은 세지 않는다"
    if len(rows) < 3:
        return check("captures/base_log.csv에 실제 장비 값 세 줄 이상", False, detail)
    found = find_check_moves(rows)
    if found:
        (ax, ay), (bx, by) = found
        return check("captures/base_log.csv에 실제 장비 값 세 줄 이상", True, f"+X로 옮김 ΔX {ax:+.1f} ΔY {ay:+.1f}, +Y로 옮김 ΔX {bx:+.1f} ΔY {by:+.1f} mm")
    check("captures/base_log.csv에 실제 장비 값 세 줄 이상", True, "+X 50 mm, +Y 50 mm로 이어진 세 줄을 찾지 못했다. 마지막 세 줄의 ΔX, ΔY가 (+50, 0), (0, +50) 모양인지 본다", passed="통과(방향 확인)")


def lab3():
    print("실습 3. 연습 로봇으로 거부를 확인하고 첫 이동")
    photos = [p for p in CAP.glob("first_move.*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    check("captures/first_move.jpg (끝단이 물체 위에 선 사진)", bool(photos), "" if photos else "첫 이동에서 끝단이 물체 위에 서면 휴대폰으로 사진을 찍어 captures/first_move.jpg로 넣는다")
    real = [r for r in read_csv(CAP / "move_log.csv") if r.get("mode") == "real"]
    detail = f"실제 장비 이동 {len(real)}회" if real else "python 3_move_above.py real로 실제 로봇을 한 번 움직이면 생긴다. 연습 로봇(real 없이) 이동은 세지 않는다"
    check("captures/move_log.csv에 실제 장비 이동 1회 이상", bool(real), detail)


def height_detail(heights, trials):
    """줄자 높이와 띄우는 높이의 평균 차이를 설명한다. 크면 (설명, True)."""
    clearance = [(cell(trials[i], "clearance_mm") if i < len(trials) else None) or CLEARANCE_MM for i in range(len(heights))]
    gap = sum(h - c for h, c in zip(heights, clearance)) / len(heights)
    text = f"줄자 높이 − 띄우는 높이 평균 {gap:+.1f} mm"
    if abs(gap) <= HEIGHT_WARN_MM:
        return text, False
    return f"{text}. {HEIGHT_WARN_MM} mm 안이 정상이다. 줄자를 끝단 옆에 세워 끝단 아래에서 물체 윗면까지 다시 재거나 z_mm와 끝단 길이 설정(TCP)을 강사에게 묻는다", True


def check_pass_limit(dist):
    if PASS_LIMIT_MM is None:
        return check("PASS_LIMIT_MM (강사가 칠판에 적은 값)", False, "비어 있다. 강사가 칠판에 적은 통과 기준(mm)을 맨 위 PASS_LIMIT_MM에 넣는다")
    if not is_num(PASS_LIMIT_MM, 0, MAX_ERROR_MM) or PASS_LIMIT_MM <= 0:
        return check("PASS_LIMIT_MM (강사가 칠판에 적은 값)", False, "0보다 크고 200 이하인 mm 값이어야 한다", fail="범위 밖")
    over = sum(d > PASS_LIMIT_MM for d in dist)
    detail = f"기준 {PASS_LIMIT_MM:g} mm" + (f", 5회 중 {over}회가 기준을 넘었다. 원인은 실습 5에서 본다" if over else ", 5회 모두 이내" if dist else "")
    check("PASS_LIMIT_MM (강사가 칠판에 적은 값)", True, detail, passed="통과(기준 초과 있음)" if over else "통과")


def near(a, b):
    """두 줄의 목표 X, Y가 0.15 mm 안에서 같은지."""
    values = [cell(r, k) for r in (a, b) for k in ("x_mm", "y_mm")]
    return None not in values and abs(values[0] - values[2]) < 0.15 and abs(values[1] - values[3]) < 0.15


def check_error_map(trials):
    """error_map.csv가 지금 5회 이동으로 만든 것인지(연습 값으로 만든 파일이면 목표 X, Y가 다르다)."""
    rows = read_csv(CAP / "error_map.csv")
    label = "captures/error_map.csv (6_error_map.py)"
    if len(rows) < 5:
        return check(label, False, "없거나 5회 표가 아니다. 5회 오차를 넣은 뒤 python 6_error_map.py를 실행한다(연습은 sample)")
    same = len(trials) >= 5 and all(near(a, b) for a, b in zip(rows[-5:], trials[-5:]))
    check(label, same, "" if same else "연습 값(sample)으로 만든 표이거나 move_log.csv의 5회와 다르다. 연습 표는 세지 않는다. 5회 오차를 넣고 python 6_error_map.py를 인자 없이 다시 실행한다")


def lab4():
    print("실습 4. 물체 자리를 바꿔 5회 오차 측정")
    trials = moves("trial")
    detail = f"측정 이동 {len(trials)}회" if len(trials) >= 5 else f"지금 {len(trials)}회. 물체 자리를 바꿔 D5 → python 2_to_base.py → python 3_move_above.py real을 5번 한다. 연습 로봇 이동은 세지 않는다"
    check("captures/move_log.csv에 실제 장비 측정 이동 5회", len(trials) >= 5, detail)
    dist = check_hand_pairs("ERROR_DX_MM, ERROR_DY_MM 5개씩", ERROR_DX_MM, ERROR_DY_MM, 5, "끝단 바로 아래 − 물체 중심 + 표시를 자로 재서 넣는다")
    state, why = list_detail(HEIGHT_RULER_MM, 5, 10, 400, "HEIGHT_RULER_MM", "줄자를 끝단 옆에 세워 끝단 아래에서 물체 윗면까지 재서 넣는다")
    heights_ok = state is None
    big = False
    if heights_ok:
        why, big = height_detail(HEIGHT_RULER_MM, trials[-5:])
    check("HEIGHT_RULER_MM 5개 (끝단 아래에서 물체 윗면까지, 10~400 mm)", heights_ok, why, fail=state or "없음", passed="통과(높이 차 큼)" if big else "통과")
    check_pass_limit(dist)
    check_error_map(trials)
    repeats, lows = moves("repeat"), moves("low")
    check("captures/move_log.csv에 같은 자리 반복(real repeat) 3회", len(repeats) >= 3, f"지금 {len(repeats)}회. 5회째 자리 그대로 python 3_move_above.py real repeat을 3번 한다" if len(repeats) < 3 else "")
    check_hand_pairs("REPEAT_DX_MM, REPEAT_DY_MM 3개씩", REPEAT_DX_MM, REPEAT_DY_MM, 3, "반복 이동마다 끝단 − 물체 중심을 자로 재서 넣는다")
    check("captures/move_log.csv에 높이 50 mm 이동(real low) 2회", len(lows) >= 2, f"지금 {len(lows)}회. 같은 자리에서 python 3_move_above.py real low를 2번 한다" if len(lows) < 2 else "")
    check_hand_pairs("LOW_DX_MM, LOW_DY_MM 2개씩", LOW_DX_MM, LOW_DY_MM, 2, "높이 50 mm 이동마다 끝단 − 물체 중심을 자로 재서 넣는다")


def offset_consistent():
    """offset.json이 지금 ERROR_DX_MM, ERROR_DY_MM 평균의 반대 부호인지. 값이 아직 없으면 True."""
    data = read_json("offset.json") or {}
    values = ERROR_DX_MM + ERROR_DY_MM
    if not all(is_num(v) for v in values) or not (is_num(data.get("dx_mm")) and is_num(data.get("dy_mm"))):
        return True
    return abs(data["dx_mm"] + sum(ERROR_DX_MM) / 5) <= 0.02 and abs(data["dy_mm"] + sum(ERROR_DY_MM) / 5) <= 0.02


def check_offset_files():
    hint = "실습 4의 5회를 마친 뒤 python 5_make_offset.py를 인자 없이 실행한다(sample로 만든 파일은 세지 않는다)"
    summary = read_json(CAP / "mm_error.json")
    if summary is None:
        check("captures/mm_error.json", False, f"없다. {hint}")
    elif summary.get("practice") is not False or not is_num(summary.get("mean_abs_mm")) or not is_num(summary.get("max_abs_mm")):
        check("captures/mm_error.json", False, f"연습 파일이라 세지 않거나 평균·최대가 없다. {hint}")
    else:
        check("captures/mm_error.json (practice false)", True, f"5회 평균 {summary['mean_abs_mm']} mm, 최대 {summary['max_abs_mm']} mm")
    offset = read_json("offset.json")
    if offset is None:
        check("offset.json", False, f"없다. {hint}")
    elif offset.get("practice") is not False or not (is_num(offset.get("dx_mm")) and is_num(offset.get("dy_mm"))):
        check("offset.json", False, f"연습 파일이라 세지 않거나 dx_mm, dy_mm가 숫자가 아니다. {hint}")
    elif not offset_consistent():
        check("offset.json", False, "지금 ERROR_DX_MM, ERROR_DY_MM 평균과 맞지 않는다. 값을 고친 뒤 python 5_make_offset.py를 다시 실행한다", fail="범위 밖")
    else:
        check("offset.json (practice false)", True, f"목표에 더할 값 X {offset['dx_mm']:+.2f}, Y {offset['dy_mm']:+.2f} mm. D7이 읽는다")


def lab5():
    print("실습 5. 오차 원인 정리하고 결과 보고")
    check_offset_files()
    offsets = moves("offset")
    check("captures/move_log.csv에 보정 이동(real offset) 3회", len(offsets) >= 3, f"지금 {len(offsets)}회. 회 1, 2, 3의 자리에 물체를 다시 놓고 python 3_move_above.py real offset을 3번 한다" if len(offsets) < 3 else "")
    after = check_hand_pairs("OFFSET_DX_MM, OFFSET_DY_MM 3개씩", OFFSET_DX_MM, OFFSET_DY_MM, 3, "보정 이동마다 끝단 − 물체 중심을 자로 재서 넣는다")
    before = [math.hypot(a, b) for a, b in zip(ERROR_DX_MM[:3], ERROR_DY_MM[:3]) if is_num(a) and is_num(b)]
    if after and len(before) == 3:
        print(f"        회 1~3 거리 보정 전 → 후 평균 {sum(before) / 3:.1f} → {sum(after) / 3:.1f} mm")


if __name__ == "__main__":
    if not Path("submit.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    lab1()
    lab2()
    lab3()
    lab4()
    lab5()
    print("모두 통과" if not missing else f"남은 항목 {len(missing)}개")
