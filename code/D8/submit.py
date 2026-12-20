"""D8 제출 확인 — 오늘 낼 파일이 있는지 보고, 파일에서 읽은 값을 보여 준다.

실행: python submit.py
- D8에는 직접 잰 값을 넣는 변수가 없다. 모든 값은 스크립트가 run_log.csv와 captures 폴더에 저장한 파일에서 읽는다. 스톱워치로 잰 DO 켜진 시간은 python 4_do_timing.py 로 파일에 넣는다.
- 카메라도 로봇도 쓰지 않는다. 실제 장비 줄(mode real, 모드 「실제 장비」)만 센다. 연습 줄은 세지 않는다.
- 실습마다 항목이 「통과」인지 본다. 마지막 줄이 「모두 통과」면 강사에게 보여 준다.
"""

import csv
import json
import re
from pathlib import Path

CAP = Path("captures")
RUN_LOG = Path("run_log.csv")
PICK_LOG = CAP / "pick_place_log.csv"
PLACE_PATH = Path("../D7/place.json")
ROBOT_PATH = Path("../D6/robot.json")
TARGET_FILE = Path("../D5/2_pick_target.py")
STAGES = ("촬영", "검출", "좌표변환", "모션+DO")
PRACTICE4_START = "15:00"  # 시간표의 실습 4 시작 시각. 실제 장비 줄을 실습 3 / 실습 5로 나누는 데만 쓴다
PRACTICE5_START = "16:05"  # 시간표가 바뀌면 이 두 값을 고친다 (2_run_all.py 맨 위 값과 같다)
missing = []


def check(label, ok, detail="", fail="없음", passed="통과", how=""):
    """항목 하나를 출력하고, 통과가 아니면 남은 항목에 넣는다. 통과가 아니고 how가 있으면 detail 대신 how(다음에 할 일)를 보인다."""
    shown = detail if ok or not how else how
    print(f"  {passed if ok else fail}  {label}{'  ' + shown if shown else ''}")
    if not ok:
        missing.append(label)


def read_csv(path):
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            return list(csv.DictReader(f))
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def read_json(path):
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def read_text(path):
    try:
        return path.read_text(encoding="utf-8")
    except (OSError, UnicodeDecodeError):
        return ""


def num(value):
    """숫자로 읽히면 float, 아니면 None."""
    try:
        return float(value)
    except (TypeError, ValueError):
        return None


def in_range(value, low, high):
    n = num(value)
    return n is not None and low <= n <= high


def const_of(path, name):
    """스크립트 맨 위 `NAME = 숫자` 줄의 숫자. 못 찾으면 None."""
    found = re.search(rf"^{name}\s*=\s*(-?\d+(?:\.\d+)?)", read_text(path), re.MULTILINE)
    return float(found.group(1)) if found else None


def at(row, key):
    return num(row.get(key))


def hhmm(row, key):
    return (row.get(key) or "")[11:16]


def image_exists(stem):
    return any(Path(f"{stem}{ext}").exists() for ext in (".jpg", ".jpeg", ".png"))


def times_ok(rows):
    return all(in_range(r.get(f"{s}_s"), 0, 600) for r in rows for s in STAGES)


def averages(rows):
    return [sum(float(r[f"{s}_s"]) for r in rows) / len(rows) for s in STAGES]


def spots_of(place):
    """place.json의 by_class에서 x_mm, y_mm가 숫자인 자리 이름 목록."""
    by_class = place.get("by_class")
    if not isinstance(by_class, dict):
        return []
    return [name for name, s in by_class.items() if isinstance(s, dict) and num(s.get("x_mm")) is not None and num(s.get("y_mm")) is not None]


def real_done(pick):
    """pick_place_log.csv에서 실제 장비로 완주한 줄."""
    return [r for r in pick if r.get("completed") == "true" and r.get("mode") == "real"]


def lab1(real):
    print("실습 1. 실제 그리퍼로 실행하고 DO 줄 자리 찾기")
    check("captures/pick_place_log.csv의 실제 장비 완주 줄", bool(real), "" if real else "python 1_pick_place.py real을 실행한다 (실습 1의 순서 3번). 경로 표와 「경로 검사 통과」를 읽고 비상정지 옆 사람을 확인한 뒤 Enter")
    base = [r for r in real if at(r, "do_on_waypoint") == 2 and at(r, "do_off_waypoint") == 5 and r.get("wait_ok") == "true"]
    detail = f"2번 Z {at(base[0], 'grip_z_mm')} mm, DO 켜져 있을 예상 {at(base[0], 'expected_do_on_s')} s" if base else "DO 켬 2번·끔 5번, wait_ok true인 실제 장비 줄이 없다. GRIP_AT = 2, RELEASE_AT = 5, GRIP_WAIT_S = 1.3 그대로 python 1_pick_place.py real을 실행한다"
    check("DO를 2번에서 켜고 5번에서 끈 실제 장비 줄", bool(base), detail)
    lab1_offset(real)


def lab1_offset(real):
    """첫 실제 장비 완주 줄에서 보정 후 − 보정 전이 offset_dx_mm와 같은지 본다."""
    label = "오프셋: 보정 후 X − 보정 전 X = offset_dx_mm (첫 실제 장비 완주 줄)"
    if not real:
        check(label, False, "실제 장비 완주 줄이 먼저 필요하다. python 1_pick_place.py real을 실행한다")
        return
    r = real[0]
    raw, obj, dx = at(r, "raw_x_mm"), at(r, "object_x_mm"), at(r, "offset_dx_mm")
    ok = None not in (raw, obj, dx) and abs(obj - raw - dx) <= 0.01
    detail = f"보정 전 X {raw} → 보정 후 X {obj}, offset_dx_mm {dx}" if ok else "raw_x_mm, offset_dx_mm 열이 없거나 값이 어긋난다. 옛 1_pick_place.py로 만든 줄이면 python 1_pick_place.py real을 다시 실행한다"
    check(label, ok, detail, fail="범위 밖")


def lab2(real, place):
    print("실습 2. 실제 장비로 분류하기")
    spots = spots_of(place)
    check("../D7/place.json에 by_class 두 자리", len(spots) >= 2, f"by_class: {', '.join(spots)}" if len(spots) >= 2 else "python 3_sort_spots.py를 실행한다 (빈칸 2곳을 먼저 채우고, 두 번째 자리가 비어 있는지 눈으로 본다)")
    named = sorted({r.get("place_spot") for r in real if r.get("place_spot") not in (None, "", "single")})
    ask = "D5 2_pick_target.py의 TARGET을 상자 번호, 원통 번호로 바꿔 python 2_run_all.py real을 각각 실행한다. 끝나면 TARGET을 되돌린다"
    check("분류: 서로 다른 클래스 자리로 간 실제 장비 완주 줄 2개", len(named) >= 2, f"place_spot: {', '.join(named)}" if len(named) >= 2 else ask)


def lab3(log, real):
    print("실습 3. 실제 장비로 3회 완주")
    runs = [r for r in log if r.get("모드") == "실제 장비" and r.get("결과") == "완주" and hhmm(r, "시각") < PRACTICE4_START]
    detail = "" if len(runs) >= 3 else f"python 2_run_all.py real을 실행한다. 지금 {len(runs)}회"
    check("run_log.csv에 실제 장비 완주 3회 이상", len(runs) >= 3, detail)
    first = [r for r in real if hhmm(r, "time") < PRACTICE4_START]
    check("pick_place_log.csv에 실제 장비 완주 줄 3개 이상", len(first) >= 3, "" if len(first) >= 3 else f"python 2_run_all.py real로 실제 장비 실행을 한다. 지금 {len(first)}개")
    lab3_do(first)
    for n in (1, 2, 3):
        check(f"captures/io_screen_{n}.jpg (I/O 화면에서 DO가 켜진 사진, png도 가능)", image_exists(CAP / f"io_screen_{n}"), how="펜던트 I/O 화면에서 DO가 켜졌을 때 사진을 찍어 이 이름으로 저장한다")
    lab3_timing()


def lab3_do(first):
    ok = len(first) >= 3 and all(at(r, "do_on_waypoint") == 2 and at(r, "do_off_waypoint") == 5 for r in first)
    got = ", ".join(f"켬 {r.get('do_on_waypoint')}번 끔 {r.get('do_off_waypoint')}번" for r in first)
    check(f"{PRACTICE4_START} 전 실제 장비 완주 줄 모두(3줄 이상) DO를 2번에서 켜고 5번에서 끔", ok, got if first else "실제 장비 완주 줄이 먼저 필요하다", fail="범위 밖" if first else "없음")


def lab3_timing():
    rows = read_csv(CAP / "do_timing.csv")
    ok = len(rows) >= 3 and all(in_range(r.get("measured_s"), 0.01, 120) for r in rows)
    if ok:
        ratios = [float(r["ratio"]) for r in rows if num(r.get("ratio")) is not None]
        detail = f"{len(rows)}회" + (f", 손÷예상 평균 {sum(ratios) / len(ratios):.3f}" if ratios else "")
    else:
        detail = "회마다 스톱워치로 잰 시간(s)을 실제 장비 완주 순서대로 python 4_do_timing.py 35.6 35.2 35.5 35.4 처럼 넣는다 (숫자는 예시. 실습 1 한 회 + 실습 3 세 회)" if len(rows) < 3 else "measured_s에 숫자가 아닌 값이 있다. python 4_do_timing.py를 다시 실행한다"
    check("captures/do_timing.csv에 손으로 잰 DO 켜진 시간 3회 이상", ok, detail, fail="없음" if len(rows) < 3 else "범위 밖")


def stops_in_lab4(log, stage, word):
    """실습 4 시간(PRACTICE4_START~PRACTICE5_START)에 stage에서 word 때문에 멈춘 실제 장비 줄."""
    return [r for r in log if r.get("모드") == "실제 장비" and PRACTICE4_START <= hhmm(r, "시각") < PRACTICE5_START and (r.get("결과") or "").startswith(stage) and word in (r.get("멈춘 이유") or "")]


def lab4(log):
    print("실습 4. 일부러 망가뜨리고 멈춘 단계 찾기")
    ask = {
        ("2단계", "클래스에 없습니다"): "D5 2_pick_target.py의 TARGET = 9로 바꿔 python 2_run_all.py real을 실행한다",
        ("3단계", "T_base_cam"): "D6 T_base_cam.json 이름을 바꿔 python 2_run_all.py real을 실행한다",
        ("4단계", "작업 범위"): "D7 place.json의 y_mm를 robot.json workspace_mm y 최솟값보다 50 작게 바꿔 python 2_run_all.py real을 실행한다 (Enter를 묻는 줄이 나오면 누르지 말고 Ctrl+C)",
    }
    for (stage, word), how in ask.items():
        check(f"run_log.csv에 실제 장비 {stage} 멈춤 줄 (이유에 「{word}」)", bool(stops_in_lab4(log, stage, word)), how=f"{how}. 끝나면 바로 되돌린다")
    lab4_restored()


def workspace_y():
    pair = (read_json(ROBOT_PATH).get("workspace_mm") or {}).get("y")
    if isinstance(pair, list) and len(pair) == 2 and all(num(v) is not None for v in pair):
        return float(pair[0]), float(pair[1])
    return None


def lab4_restored():
    target = const_of(TARGET_FILE, "TARGET")
    check("되돌림: D5 TARGET이 망가뜨린 값 9가 아닌 정수", target is not None and target != 9, f"지금 TARGET {target:g}" if target is not None else "../D5/2_pick_target.py 맨 위 TARGET = 숫자 줄을 읽지 못했다. 파일이 있고 TARGET이 정수인지 본다", fail="범위 밖" if TARGET_FILE.exists() else "없음")
    check("되돌림: D6 T_base_cam.json", Path("../D6/T_base_cam.json").exists(), how="이름을 바꿨으면 원래 이름 T_base_cam.json으로 되돌린다")
    place = read_json(PLACE_PATH)
    y, box = num(place.get("y_mm")), workspace_y()
    ok = y is not None and (box[0] <= y <= box[1] if box else y != -400)
    check("되돌림: D7 place.json y_mm가 ../D6/robot.json 작업 범위 Y 안", ok, f"지금 y_mm {y:g}" if y is not None else "", fail="범위 밖" if y is not None else "없음", how="D8 폴더에서 python 3_sort_spots.py undo를 실행한 뒤 python 3_sort_spots.py를 다시 실행한다")
    check("되돌림: place.json by_class 두 자리", len(spots_of(place)) >= 2, how="python 3_sort_spots.py를 다시 실행한다")


def lab5_real(log):
    real = [r for r in log if r.get("모드") == "실제 장비" and not PRACTICE4_START <= hhmm(r, "시각") < PRACTICE5_START]
    stops = [r for r in real if r.get("결과") != "완주"]
    names = "".join(f" / {hhmm(r, '시각')} {r.get('결과')}" for r in stops)
    done = len(real) - len(stops)
    check("run_log.csv에 실제 장비 줄", bool(real), f"완주 {done}회, 멈춤 {len(stops)}회{names}" if real else "python 2_run_all.py real 을 먼저 실행한다 (실습 3)")
    rerun = [r for r in real if r.get("결과") == "완주" and hhmm(r, "시각") >= PRACTICE5_START]
    check(f"실습 5의 real 재실행 완주 줄 (시각 {PRACTICE5_START} 이후)", bool(rerun), how="고친 뒤 python 2_run_all.py real을 한 번 더 실행한다. 경로 표를 읽고 비상정지 옆 사람을 확인한 뒤 Enter")


def lab5_chain():
    data = read_json(CAP / "error_chain.json")
    rows = data.get("rows") if isinstance(data.get("rows"), list) else []
    days = {r.get("day"): r for r in rows if isinstance(r, dict)}
    ok = len(rows) >= 2 and ("D6" not in days or "D7" not in days or num(data.get("gain_pct")) is not None)
    gain = num(data.get("gain_pct"))
    found = ", ".join(days) + (f" 줄, 오프셋 효과 {gain:+.0f}%" if gain is not None else " 줄")
    check("captures/error_chain.json (D2~D7 mm 오차 표와 오프셋 효과 %)", ok, found, how="빈칸(오프셋 효과 식)을 채워 python 5_error_chain.py를 실행한다. mm_error.json이 두 날 이상 있어야 한다")


def main():
    log, pick = read_csv(RUN_LOG), read_csv(PICK_LOG)
    real = real_done(pick)
    place = read_json(PLACE_PATH)
    lab1(real)
    lab2(real, place)
    lab3(log, real)
    lab4(log)
    print("실습 5. 실행 기록 정리하고 결과 보고")
    lab5_real(log)
    lab5_chain()


EXTRAS = [  # (실습, 만들어지는 파일, 만드는 명령). 「모두 통과」에는 넣지 않는다
    ("실습 1", "captures/do_timeline.png", "python 1a_do_timeline_png.py"),
    ("실습 2", "captures/stage_spread.csv", "python 2a_stage_spread.py real"),
    ("실습 3", "captures/do_delay_sweep.csv", "python 3b_do_delay_sweep.py"),
    ("실습 4", "captures/failure_table.csv", "python 4b_failure_table.py real"),
    ("실습 5", "captures/throughput.csv", "python 5b_throughput.py real"),
]


def extras():
    """더 해 보는 실습이 만든 파일이 있는지만 보여 준다. 없어도 남은 항목으로 세지 않는다."""
    print("더 해 보기 (「모두 통과」와 상관없다)")
    for lab, path, command in EXTRAS:
        made = Path(path).exists()
        print(f"  {'있음' if made else '없음'}  {lab} {path}{'' if made else '  ' + command + '로 만든다'}")


if __name__ == "__main__":
    if not Path("submit.py").exists():
        raise SystemExit("터미널이 code/D8 폴더가 아닙니다. cd code/D8로 옮긴 뒤 다시 실행하세요.")
    main()
    extras()
    print("모두 통과" if not missing else f"남은 항목 {len(missing)}개")
