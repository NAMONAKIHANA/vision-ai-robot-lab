"""D7 제출 확인 — 오늘 낼 파일이 있는지 보고, 눈으로 보거나 자로 잰 값을 넣는다.

실행: python submit.py
- 아래 변수에 눈으로 보거나 자로 잰 값을 넣는다(어긋남은 mm 숫자, 끝단이 바로 위였는지는 True / False). 나머지는 스크립트가 만든 파일에서 읽는다. 카메라와 로봇은 쓰지 않는다.
- 실습마다 항목이 「통과」인지 본다. 마지막 줄이 「모두 통과」면 강사에게 보여 준다.
"""

import csv
import json
import math
import re
from pathlib import Path

# 실습 3: 같은 물체 자리에서 D6 보정을 켠 1회(python 2_move_path.py real measure)와 보정을 끈 1회(real nooffset measure)의
# 2번(집는 높이) 어긋남을 자로 잰다. 끝단 바로 아래 − 물체 중심 표시, 베이스 +X, +Y 쪽이 +. 단위 mm. 예: 1.5
L3_DX_MM = None
L3_DY_MM = None
NOOFFSET_DX_MM = None
NOOFFSET_DY_MM = None
# 실습 4: 5회 완주마다 2번(집는 높이)에서 끝단 바로 아래와 물체 중심 표시의 어긋남을 자로 잰다(mm). 회 순서대로 5개씩. 예: [0.8, -0.4, 1.1, -1.5, 0.6]
ARRIVE_DX_MM = [None, None, None, None, None]
ARRIVE_DY_MM = [None, None, None, None, None]
# 실습 4: 5회 완주마다 끝단을 옆에서 눈으로 보고 True / False를 넣는다. 회 순서대로 5개씩.
# 2번(집는 높이)에서 끝단이 물체 바로 위였나, 5번(놓는 높이)에서 놓을 곳 바로 위였나. 예: [True, True, False, True, True]
AT_PICK_OK = [None, None, None, None, None]
AT_PLACE_OK = [None, None, None, None, None]
# 실습 5 분류 2회(클래스마다 1회): 5번(놓는 높이)에서 끝단이 그 클래스 놓을 곳 바로 위였나. 회 순서대로 2개. 예: [True, False]
SORT_AT_PLACE_OK = [None, None]
# 실습 5: 줄자로 잰 물체 높이(mm). base_target.json의 z_mm(물체 윗면 Z)에서 빼서 작업대 면 Z를 구한다. 예: 45
OBJECT_HEIGHT_MM = None
# 실습 5: 줄자로 잰 작업대 위 가장 높은 물건의 높이(mm). 예: 120
HIGHEST_ITEM_MM = None

D6 = Path("../D6")
PATH_LOG = Path("captures") / "path_log.csv"
SETTING_NAMES = ["SAFE_Z_MM", "DOWN_MM", "TRAVEL_MM_S", "NEAR_MM_S"]
PRACTICE_SETTINGS = {"SAFE_Z_MM": 200.0, "DOWN_MM": 20.0, "TRAVEL_MM_S": 20.0, "NEAR_MM_S": 20.0}
MAX_ABS_MM = 3000.0  # 로봇 팔이 닿을 수 있는 거리보다 충분히 큰 값. 이보다 크면 잘못 넣은 것으로 본다
MOVED_MM = 10.0  # 물체 자리를 바꾼 회는 앞 회와 이만큼 떨어져 있어야 한다(t08_moved.py와 같은 값)
missing = []


def check(label, ok, detail="", fail="없음", passed="통과"):
    """항목 하나를 출력하고, 통과가 아니면 남은 항목에 넣는다."""
    print(f"  {passed if ok else fail}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        missing.append(label)


def in_range(value, low, high):
    return isinstance(value, (int, float)) and not isinstance(value, bool) and low <= value <= high


def check_ruler(label, value, low, high, action):
    """잰 값이 숫자로 들어 있고 low~high 안인지 본다."""
    fail = "없음" if value is None else "범위 밖"
    detail = str(value) if in_range(value, low, high) else (action if value is None else f"{value!r}는 {low}~{high} 밖이다. 단위와 부호를 확인하고 숫자로 다시 넣는다")
    check(f"{label} ({low}~{high} mm)", in_range(value, low, high), detail, fail)


def check_list(label, values, count, valid, action):
    """리스트 변수에 count개가 모두 들어 있고 valid(값)인지 본다. 빈 칸(None)은 몇 번째인지 알려 준다."""
    if not isinstance(values, list) or len(values) != count:
        check(label, False, f"{count}개짜리 리스트여야 한다. {action}", "범위 밖")
        return
    empty = [str(i + 1) for i, v in enumerate(values) if v is None]
    if empty:
        check(label, False, f"{', '.join(empty)}번째 칸이 None이다. {action}")
        return
    bad = [str(i + 1) for i, v in enumerate(values) if not valid(v)]
    check(label, not bad, str(values) if not bad else f"{', '.join(bad)}번째 값이 알맞지 않다. {action}", "범위 밖")


def check_numbers(label, values, count, low, high, action):
    check_list(f"{label} ({low}~{high} mm)", values, count, lambda v: in_range(v, low, high), action)


def check_bools(label, values, count, action):
    check_list(label, values, count, lambda v: isinstance(v, bool), action)


def number(text):
    """CSV 칸의 글자를 숫자로 바꾼다. 비었거나 숫자가 아니면 None."""
    try:
        return float(text)
    except (TypeError, ValueError):
        return None


def read_csv(path):
    if not path.exists():
        return []
    try:
        with path.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def read_json(path):
    """JSON 파일을 사전으로 읽는다. 없거나 깨졌으면 None."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None
    return data if isinstance(data, dict) else None


def complete_runs(mode):
    """path_log.csv에서 경유점 6개를 모두 지나 홈 포즈로 돌아온 실행만 순서대로 모은다."""
    return [r for r in read_csv(PATH_LOG) if r.get("mode") == mode and r.get("reached") == "6" and r.get("home_ok") == "1"]


def with_offset(runs, used):
    """D6 보정을 쓴(offset_used 1) 줄 또는 쓰지 않은(0) 줄. 칸이 비면 쓰지 않은 것으로 본다."""
    return [r for r in runs if (r.get("offset_used") or "0") == ("1" if used else "0")]


def check_runs(label, runs, need, action):
    detail = f"지금 {len(runs)}회, 필요 {need}회" + ("" if len(runs) >= need else f". {action}")
    check(label, len(runs) >= need, detail)


def read_settings():
    """2_move_path.py 맨 위 조 설정 4개를 숫자로 읽는다. 없으면 그 이름은 빠진다."""
    path = Path("2_move_path.py")
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    found = {k: re.search(rf"^{k} = (-?[0-9.]+)", text, re.MULTILINE) for k in SETTING_NAMES}
    return {k: float(m.group(1)) for k, m in found.items() if m}


def robot_limits():
    """../D6/robot.json에서 작업 범위 Z 위쪽 끝과 속도 상한을 읽는다. 없으면 None."""
    robot = read_json(D6 / "robot.json") or {}
    z = (robot.get("workspace_mm") or {}).get("z")
    z_high = z[1] if isinstance(z, list) and len(z) == 2 and in_range(z[1], -1e5, 1e5) else None
    speed = robot.get("speed_max_mm_s")
    return z_high, speed if in_range(speed, 0, 1e5) else None


def place_ok(spot):
    return isinstance(spot, dict) and all(in_range(spot.get(k), -MAX_ABS_MM, MAX_ABS_MM) for k in ("x_mm", "y_mm", "z_mm"))


def lab1():
    print("실습 1. 놓을 곳 저장하고 경로 표 채우기")
    place = read_json(Path("place.json"))
    if place is None:
        check("place.json (실제 장비 값)", False, "파일이 없거나 깨져 있다. 물체를 놓을 곳에 두고 D5, D6을 한 뒤 python 1_save_place.py를 실행한다")
        check("place.json의 by_class에 클래스 2개", False, "먼저 place.json이 필요하다")
        return
    if not place_ok(place):
        check("place.json (실제 장비 값)", False, "x_mm, y_mm, z_mm가 숫자가 아니거나 너무 크다. python 1_save_place.py를 다시 실행한다", "범위 밖")
    elif place.get("practice") is not False:
        check("place.json (실제 장비 값)", False, "연습 파일이라 세지 않는다(practice가 true). 실제 장비로 D5, D6을 한 뒤 python 1_save_place.py를 실행한다")
    else:
        check("place.json (실제 장비 값)", True, f"공통 X {place['x_mm']:.1f}, Y {place['y_mm']:.1f}, Z {place['z_mm']:.1f} mm")
    by_class = place.get("by_class") if isinstance(place.get("by_class"), dict) else {}
    good = [k for k, v in by_class.items() if place_ok(v)]
    real = place.get("practice") is False
    detail = f"{', '.join(good)}" if len(good) >= 2 and real else "클래스마다 물체를 놓을 곳에 두고 D5, D6을 한 뒤 python 1_save_place.py class를 2번 실행한다" + ("" if real else ". 연습 파일의 상자, 원통은 세지 않는다")
    check("place.json의 by_class에 클래스 2개", len(good) >= 2 and real, detail)


def lab2():
    print("실습 2. 빈칸 4개 채우고 실제 로봇으로 첫 완주")
    path = Path("2_move_path.py")
    text = path.read_text(encoding="utf-8") if path.exists() else ""
    blanks = [str(n) for n, line in enumerate(text.splitlines(), 1) if "_" * 4 in line and not line.lstrip().startswith("#")]
    detail = "" if text and not blanks else ("2_move_path.py가 없다. code/D7 폴더에서 git pull로 받는다" if not text else f"{', '.join(blanks)}번째 줄에 빈칸(____)이 남아 있다. make_path, apply_offset, choose_place 빈칸 4곳을 t03, t10, t11 줄로 채운다")
    check("2_move_path.py 빈칸 4곳을 채웠다", bool(text) and not blanks, detail)
    on = with_offset(complete_runs("real"), True)
    check_runs("path_log.csv에 실제 장비 완주 1회 (D6 보정 켠)", on, 1, "연습 로봇(practice) 줄은 세지 않는다. python 2_move_path.py real을 실행한다. 「완주: …」 줄이 나와야 센다")
    faults = read_csv(Path("captures") / "fault_log.csv")
    codes = {r.get("fault") for r in faults}
    want = {f"F{i}" for i in range(7)}
    passed = ", ".join(r["fault"] for r in faults if r.get("stopped") == "0" and r.get("fault") != "F0")
    detail = f"이동 전 검사를 통과한 고장: {passed or '없음'}" if want <= codes else "python 3_fault_inject.py를 실행한다(먼저 python 3_fault_inject.py list로 통과할 번호를 먼저 정해 둔다)"
    check("captures/fault_log.csv (F0~F6)", want <= codes, detail)


def lab3():
    print("실습 3. 실제 로봇으로 완주")
    photos = [p for p in Path("captures").glob("place_photo.*") if p.suffix.lower() in (".jpg", ".jpeg", ".png")]
    check("captures/place_photo.jpg", bool(photos), "" if photos else "끝단이 놓을 곳 위에 멈춘 사진을 이 이름으로 captures 폴더에 둔다")
    real = complete_runs("real")
    on, off = with_offset(real, True), with_offset(real, False)
    note = "연습 로봇(practice) 줄은 세지 않는다."
    check_runs("path_log.csv에 실제 장비 완주, D6 보정 켠 2회 (실습 2의 1회 + 실습 3의 1회)", on, 2, f"{note} python 2_move_path.py real measure를 실행한다")
    check_runs("path_log.csv에 실제 장비 완주, 보정 끈 1회 (nooffset)", off, 1, f"{note} 같은 자리에서 python 2_move_path.py real nooffset measure를 실행한다")
    times = [number(on[1].get(f"t{i}_s")) for i in range(1, 7)] if len(on) > 1 else []
    ok = len(times) == 6 and all(t is not None for t in times)
    detail = "구간별 실제 시간(s) " + " ".join(f"{i}번 {t:.1f}" for i, t in enumerate(times, 1)) if ok else "보정 켠 완주 2회가 먼저 필요하다. 두 번째 줄(실습 3)의 t1_s~t6_s가 구간별 시간이다"
    check("구간별 도착 시간 t1_s~t6_s (path_log.csv)", ok, detail)
    check_ruler("L3_DX_MM", L3_DX_MM, -50, 50, "보정 켠 1회에서 2번에 멈췄을 때 끝단 − 물체 중심의 X 어긋남을 자로 재어 맨 위에 넣는다")
    check_ruler("L3_DY_MM", L3_DY_MM, -50, 50, "같은 회의 Y 어긋남을 자로 재어 맨 위에 넣는다")
    check_ruler("NOOFFSET_DX_MM", NOOFFSET_DX_MM, -50, 50, "nooffset 1회에서 2번에 멈췄을 때 X 어긋남을 같은 방법으로 재어 맨 위에 넣는다")
    check_ruler("NOOFFSET_DY_MM", NOOFFSET_DY_MM, -50, 50, "nooffset 1회의 Y 어긋남을 재어 맨 위에 넣는다")


def xy(row):
    return number(row.get("object_x_mm")), number(row.get("object_y_mm"))


def measured_spots(runs):
    """runs(보정 켠 실제 장비 완주 줄, 순서대로)에서 measure를 붙여 돈 줄만 골라 물체 자리마다 (그 줄의 순번, 줄) 하나씩 돌려준다.

    앞 자리와 MOVED_MM 안이면 같은 회를 다시 돈 것으로 보고 뒤 줄로 바꾼다. 0번이 실습 3의 1회, 1~5번이 실습 4의 5회다.
    measure 없이 돈 줄(실습 2, 분류, 실습 5)은 넣지 않으므로 그런 줄이 사이에 있어도 5회가 밀리지 않는다. 3_arrival_error.py도 이 함수를 쓴다.
    """
    spots = []
    for index, row in enumerate(runs):
        if row.get("measure") != "1":
            continue
        again = bool(spots) and None not in xy(row) + xy(spots[-1][1]) and math.dist(xy(row), xy(spots[-1][1])) < MOVED_MM
        if again:
            spots[-1] = (index, row)
        else:
            spots.append((index, row))
    return spots


def check_sort(rows):
    """분류 2회를 했는지 본다. rows는 5회째 뒤의 완주 줄이다(5회가 모자라면 빈 목록).

    클래스 놓을 곳으로 간 줄 중 놓을 곳 이름이 서로 다른 것이 2개 있으면 통과다. 같은 클래스로 두 번 돈 뒤 다른 클래스로 다시 돌아도 센다.
    """
    places = [r.get("place") for r in rows if r.get("place") != "공통"]
    kinds = list(dict.fromkeys(places))  # 처음 나온 순서로 겹치지 않게
    if len(places) < 2:
        return False, f"지금 분류 {len(places)}회, 필요 2회. 5회를 끝낸 뒤 물체 종류가 다른 2회를 measure 없이 python 2_move_path.py real로 실행한다"
    if len(kinds) < 2:
        return False, f"분류 {len(places)}회의 path_log.csv place 칸이 모두 {kinds[0]}이다. 클래스 이름 두 개가 서로 달라야 한다. D5 TARGET을 다른 물체로 바꿔 한 번 더 돈다. 이름이 by_class에 없으면 python 1_save_place.py class로 저장하고 다시 돈다"
    return True, f"놓을 곳 {kinds[0]}, {kinds[1]}"


def lab4():
    print("실습 4. 물체 자리를 바꿔 5회 완주")
    on = with_offset(complete_runs("real"), True)
    five = measured_spots(on)[1:6]
    action = "물체 자리를 바꾸고 D5, D6을 다시 한 뒤 python 2_move_path.py real measure를 실행한다. 실습 3의 1회 뒤부터 세고, measure 없이 돈 줄은 세지 않는다. 앞 회에서 10 mm 안으로 다시 돈 줄은 새 회가 아니라 그 회를 다시 돈 것으로 센다"
    check_runs("path_log.csv에 실제 장비 measure 완주 5회 (보정 켠, 자리가 앞 회와 10 mm 이상 다른 회)", five, 5, action)
    check_bools("AT_PICK_OK (5개)", AT_PICK_OK, 5, "회마다 2번(집는 높이)에서 끝단이 물체 바로 위였는지 True 또는 False를 넣는다")
    check_bools("AT_PLACE_OK (5개)", AT_PLACE_OK, 5, "회마다 5번(놓는 높이)에서 끝단이 놓을 곳 바로 위였는지 True 또는 False를 넣는다")
    check_numbers("ARRIVE_DX_MM (5개)", ARRIVE_DX_MM, 5, -50, 50, "회마다 2번에서 멈췄을 때 X 어긋남(끝단 − 물체 중심)을 자로 재어 넣는다")
    check_numbers("ARRIVE_DY_MM (5개)", ARRIVE_DY_MM, 5, -50, 50, "회마다 2번에서 멈췄을 때 Y 어긋남을 자로 재어 넣는다")
    error = read_json(Path("captures") / "mm_error.json")
    if error is None:
        detail = "captures/mm_error.json이 없다. 위 값 변수를 채우고 python 3_arrival_error.py를 실행한다"
    elif error.get("practice") is not False or error.get("n") != 5:
        detail = "연습 값으로 만든 파일이라 세지 않는다. python 3_arrival_error.py를 다시 실행한다"
    else:
        detail = f"평균 {error.get('mean_abs_mm')} mm, 최대 {error.get('max_abs_mm')} mm"
    check("captures/mm_error.json (실제 장비 5회)", error is not None and error.get("practice") is False and error.get("n") == 5, detail)


def check_settings(settings, base):
    """조 설정 4개가 숫자이고 robot.json 한도 안인지, SAFE_Z_MM이 가장 높은 물건 위인지 본다."""
    z_high, speed_max = robot_limits()
    if len(settings) < 4 or not all(v > 0 for v in settings.values()):
        check("2_move_path.py 맨 위 조 설정 4개", False, "SAFE_Z_MM, DOWN_MM, TRAVEL_MM_S, NEAR_MM_S가 0보다 큰 숫자여야 한다. 맨 위 4줄을 고친다", "범위 밖" if settings else "없음")
        return
    over_z = z_high is not None and settings["SAFE_Z_MM"] > z_high
    over_speed = speed_max is not None and max(settings["TRAVEL_MM_S"], settings["NEAR_MM_S"]) > speed_max
    detail = " ".join(f"{k} {v:g}" for k, v in settings.items())
    if over_z:
        detail += f". SAFE_Z_MM이 작업 범위 Z 위쪽 끝 {z_high:g} mm보다 높다. 낮춘다"
    if over_speed:
        detail += f". 속도가 상한 {speed_max:g} mm/s보다 높다. 낮춘다"
    unchanged = settings == PRACTICE_SETTINGS
    if unchanged:
        detail += ". 연습 값 그대로라 세지 않는다. 우리 작업대에 맞게 정해 맨 위 값을 고친다(실습 5 순서 2)"
    bad = over_z or over_speed
    check("2_move_path.py 맨 위 조 설정 4개 (Z 위쪽 끝 이하, 속도 상한 이하)", not (bad or unchanged), detail, "범위 밖" if bad else "없음")
    top_z = None
    if in_range(OBJECT_HEIGHT_MM, 1, 300) and in_range(HIGHEST_ITEM_MM, 1, 1000) and base and in_range(base.get("z_mm"), -MAX_ABS_MM, MAX_ABS_MM):
        top_z = base["z_mm"] - OBJECT_HEIGHT_MM + HIGHEST_ITEM_MM
    if top_z is None:
        check("SAFE_Z_MM이 가장 높은 물건 윗면 Z + DOWN_MM보다 높다", False, "OBJECT_HEIGHT_MM, HIGHEST_ITEM_MM과 ../D6/base_target.json의 z_mm가 있어야 계산한다")
        return
    need = top_z + settings["DOWN_MM"]
    check("SAFE_Z_MM이 가장 높은 물건 윗면 Z + DOWN_MM보다 높다", settings["SAFE_Z_MM"] > need, f"가장 높은 물건 윗면 Z {top_z:.1f} mm + DOWN_MM = {need:.1f} mm, SAFE_Z_MM {settings['SAFE_Z_MM']:g} mm" + ("" if settings["SAFE_Z_MM"] > need else ". SAFE_Z_MM을 올린다"), "범위 밖")


def lab5():
    print("실습 5. 조 설정 정리하고 결과 보고")
    on = with_offset(complete_runs("real"), True)
    five = measured_spots(on)[1:6]
    ok, detail = check_sort(on[five[-1][0] + 1 :] if len(five) == 5 else [])
    check("path_log.csv에 클래스별 놓을 곳으로 분류 2회", ok, detail)
    check_bools("SORT_AT_PLACE_OK (2개)", SORT_AT_PLACE_OK, 2, "분류 회마다 5번에서 끝단이 그 클래스 놓을 곳 바로 위였는지 True 또는 False를 넣는다")
    check_ruler("OBJECT_HEIGHT_MM", OBJECT_HEIGHT_MM, 1, 300, "물체 높이를 줄자로 재어 맨 위에 넣는다")
    check_ruler("HIGHEST_ITEM_MM", HIGHEST_ITEM_MM, 1, 1000, "작업대 위 가장 높은 물건의 높이를 줄자로 재어 맨 위에 넣는다")
    check_settings(read_settings(), read_json(D6 / "base_target.json"))
    check_runs("path_log.csv에 조 설정으로 실제 장비 완주 1회 (위 9회 + 1회)", on, 10, "2_move_path.py 맨 위 조 설정을 정한 뒤 python 2_move_path.py real을 실행한다")
    if len(on) >= 10:
        print(f"        조 설정으로 돈 1회(가장 나중 완주): 예상 {on[-1].get('expected_total_s')} s, 실제 {on[-1].get('actual_total_s')} s")


EXTRAS = [  # (실습, 만들어지는 파일, 만드는 명령). 「모두 통과」에는 넣지 않는다
    ("실습 1", "captures/place_map.png", "python 1b_place_map.py"),
    ("실습 2", "captures/speed_sweep.png", "python 2b_speed_sweep.py"),
    ("실습 2", "captures/path_view.png", "python 2c_path_view.py"),
    ("실습 3", "captures/segment_share.csv", "python 3b_segment_share.py"),
    ("실습 4", "captures/offset_effect.csv", "python 4b_offset_effect.py"),
    ("실습 5", "captures/safez_tradeoff.csv", "python 5b_safez_tradeoff.py"),
]


def extras():
    """더 해 보는 실습이 만든 파일이 있는지만 보여 준다. 없어도 남은 항목으로 세지 않는다."""
    print("더 해 보기 (「모두 통과」와 상관없다)")
    for lab, path, command in EXTRAS:
        made = Path(path).exists()
        print(f"  {'있음' if made else '없음'}  {lab} {path}{'' if made else '  ' + command + '로 만든다'}")


if __name__ == "__main__":
    if not Path("submit.py").exists():
        raise SystemExit("터미널이 code/D7 폴더가 아닙니다. cd code/D7로 옮긴 뒤 다시 실행하세요.")
    lab1()
    lab2()
    lab3()
    lab4()
    lab5()
    extras()
    print("모두 통과" if not missing else f"남은 항목 {len(missing)}개")
