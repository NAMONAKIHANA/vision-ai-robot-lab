"""D7 실습 4 — 자로 잰 도착 어긋남으로 오차 파일 captures/mm_error.json을 만든다. D9가 이 파일을 읽는다.

실행: python 3_arrival_error.py          submit.py의 ARRIVE_DX_MM, ARRIVE_DY_MM와 captures/path_log.csv의 D6 보정 켠 실제 장비 measure 5회로 만든다
      python 3_arrival_error.py sample   코드 확인용 가상 값으로 만든다. 결과에 practice true가 붙는다. 수업에서는 쓰지 않는다
어긋남 = 2번(집는 높이)에서 끝단 바로 아래 − 물체 중심 표시. 베이스 +X, +Y 방향이 +다.
결과: captures/mm_error.json (5회 각각의 거리, 평균, 최대). D6의 보정 전 오차(../D6/captures/mm_error.json)와 나란히 보여 준다.
"""

import csv
import json
import math
import sys
from pathlib import Path

from submit import (
    ARRIVE_DX_MM,
    ARRIVE_DY_MM,
    AT_PICK_OK,
    AT_PLACE_OK,
    L3_DX_MM,
    L3_DY_MM,
    NOOFFSET_DX_MM,
    NOOFFSET_DY_MM,
    measured_spots,
)

PATH_LOG = Path("captures") / "path_log.csv"
MM_ERROR_PATH = Path("captures") / "mm_error.json"
D6_ERROR_PATH = Path("../D6/captures/mm_error.json")
D6_OFFSET_PATH = Path("../D6/offset.json")
RULER_TICK_MM = 0.5  # 자 눈금. 이보다 작은 차이는 자로 구분하지 못한다
# 연습 값: D5 연습 장면 0~4번의 베이스 X, Y와 가상의 어긋남(mm). 자로 잰 값이 아니다
SAMPLE_XY = [(423.8, -34.4), (457.5, -39.1), (463.3, -47.8), (512.0, 59.0), (484.0, 74.4)]
SAMPLE_DX = [0.8, -0.4, 1.1, -1.5, 0.6]
SAMPLE_DY = [0.3, 0.9, -0.2, 0.5, -0.7]


def complete_runs(mode: str) -> list[dict]:
    """path_log.csv에서 경유점 6개를 모두 지나 홈 포즈로 돌아온 실행만 순서대로 모은다."""
    if not PATH_LOG.exists():
        return []
    with PATH_LOG.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["mode"] == mode and r["reached"] == "6" and r.get("home_ok") == "1"]


def with_offset(runs: list[dict], used: bool) -> list[dict]:
    """path_log.csv 줄 중 D6 보정을 쓴(offset_used 1) 줄 또는 쓰지 않은(0) 줄. 옛 파일처럼 칸이 비면 쓰지 않은 것으로 본다."""
    return [r for r in runs if (r.get("offset_used") or "0") == ("1" if used else "0")]


def real_trials() -> tuple[list[str], list[float], list[float], list[dict]]:
    """보정 켠 실제 장비 measure 완주 5회(실습 3의 1회 뒤)의 이름, submit.py 어긋남, path_log.csv 줄.

    같은 자리에서 다시 돈 줄은 뒤 줄 하나로 세고, measure 없이 돈 줄은 세지 않는다(submit.py measured_spots).
    """
    runs = [row for _, row in measured_spots(with_offset(complete_runs("real"), True))[1:6]]
    values = ARRIVE_DX_MM + ARRIVE_DY_MM
    if len(runs) < 5 or any(v is None for v in values):
        raise SystemExit(f"실습 4의 보정 켠 measure 5회 완주(path_log.csv에서 실습 3의 1회 뒤, 자리가 앞 회와 10 mm 이상 다른 회만 센다. 지금 {len(runs)}회)와 submit.py의 ARRIVE_DX_MM, ARRIVE_DY_MM 5개씩이 먼저 필요합니다.")
    names = [f"회{i + 1} {r['place']} (X {float(r['object_x_mm']):.0f}, Y {float(r['object_y_mm']):.0f})" for i, r in enumerate(runs)]
    return names, ARRIVE_DX_MM, ARRIVE_DY_MM, runs


def write_file(names: list[str], dx: list[float], dy: list[float], practice: bool) -> dict:
    dist = [math.hypot(a, b) for a, b in zip(dx, dy)]
    rows = [{"name": n, "measured_mm": round(d, 2), "reference_mm": 0.0, "error_mm": round(d, 2)} for n, d in zip(names, dist)]
    summary = {
        "day": "D7",
        "what": "D6 보정을 적용해 끝단을 물체 위로 보낸 5회, 2번(집는 높이)에서 끝단 바로 아래와 물체 중심 표시 사이 거리(자로 잰 ΔX, ΔY의 √합). 기준은 0 mm",
        "unit": "mm",
        "practice": practice,
        "n": len(rows),
        "mean_abs_mm": round(sum(dist) / len(dist), 2),
        "max_abs_mm": round(max(dist), 2),
        "rows": rows,
    }
    MM_ERROR_PATH.parent.mkdir(exist_ok=True)
    MM_ERROR_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"저장: {MM_ERROR_PATH.as_posix()} (평균 {summary['mean_abs_mm']} mm, 최대 {summary['max_abs_mm']} mm)")
    return summary


def show_offset_scale() -> None:
    """D6 보정 크기가 자 눈금의 몇 배인지 보여 준다. 눈금 2배보다 작으면 보정 켠 줄과 끈 줄의 차이를 자로 구분하지 못한다."""
    if not D6_OFFSET_PATH.exists():
        return
    offset = json.loads(D6_OFFSET_PATH.read_text(encoding="utf-8"))
    size = math.hypot(offset["dx_mm"], offset["dy_mm"])
    print(f"D6 보정 크기: {size:.2f} mm = 자 눈금 {RULER_TICK_MM} mm의 {size / RULER_TICK_MM:.1f}배")
    if size < 2 * RULER_TICK_MM:
        print(f"참고: 보정이 눈금의 2배({2 * RULER_TICK_MM:.1f} mm)보다 작아서 보정 켠 어긋남과 끈 어긋남의 차이를 이 자로는 구분하지 못한다. 두 값이 비슷한 것은 오류가 아니다.")


def show_compare(summary: dict, dx: list[float], dy: list[float]) -> None:
    print(f"남은 치우침(5회 평균): X {sum(dx) / len(dx):+.2f} mm, Y {sum(dy) / len(dy):+.2f} mm. 0에 가까우면 보정 방향과 크기가 맞았다")
    show_offset_scale()
    if summary["practice"] is False and all(isinstance(v, (int, float)) for v in (L3_DX_MM, L3_DY_MM, NOOFFSET_DX_MM, NOOFFSET_DY_MM)):
        on, off = math.hypot(L3_DX_MM, L3_DY_MM), math.hypot(NOOFFSET_DX_MM, NOOFFSET_DY_MM)
        print(f"같은 자리 1회: 보정 켠 {on:.1f} mm, nooffset {off:.1f} mm, 차이 {off - on:+.1f} mm (눈금 {RULER_TICK_MM} mm의 {abs(off - on) / RULER_TICK_MM:.1f}배)")
    if not D6_ERROR_PATH.exists():
        print("D6 오차 파일(../D6/captures/mm_error.json)이 없어 비교하지 않는다.")
        return
    d6 = json.loads(D6_ERROR_PATH.read_text(encoding="utf-8"))
    print(f"D6 보정 전 오차: 평균 {d6.get('mean_abs_mm')} mm, 최대 {d6.get('max_abs_mm')} mm ({'연습 값' if d6.get('practice') else '실제 장비 값'})")
    print(f"D7 보정 후 오차: 평균 {summary['mean_abs_mm']} mm, 최대 {summary['max_abs_mm']} mm")
    if d6.get("practice") is not summary["practice"]:
        print("참고: 한쪽만 연습 값이라 두 값을 견주지 못한다.")


def flag_mark(value: object) -> str:
    return "○" if value is True else "×" if value is False else "-"


def show_trials(runs: list[dict], dx: list[float], dy: list[float]) -> None:
    """5회 표: 물체 자리, 잰 어긋남, 끝단이 바로 위였는지(submit.py), 예상·실제 합계(path_log.csv)."""
    print("회  물체 X  물체 Y  어긋남 X  어긋남 Y  거리  2번 위  5번 위  예상 합계  실제 합계")
    for i, r in enumerate(runs):
        print(
            f"{i + 1}  {float(r['object_x_mm']):7.1f} {float(r['object_y_mm']):7.1f}"
            f"  {dx[i]:+8.1f}  {dy[i]:+8.1f}  {math.hypot(dx[i], dy[i]):4.1f}"
            f"  {flag_mark(AT_PICK_OK[i]):>5}  {flag_mark(AT_PLACE_OK[i]):>5}"
            f"  {r['expected_total_s']:>8}  {r['actual_total_s']:>8}"
        )
    n = len(runs)
    print(f"평균: 거리 {sum(math.hypot(a, b) for a, b in zip(dx, dy)) / n:.1f} mm  예상 합계 {sum(float(r['expected_total_s']) for r in runs) / n:.1f} s  실제 합계 {sum(float(r['actual_total_s']) for r in runs) / n:.1f} s")


def main() -> None:
    if sys.argv[1:] not in ([], ["sample"]):
        raise SystemExit("인자는 없거나 sample 하나다. python 3_arrival_error.py 또는 python 3_arrival_error.py sample")
    sample = sys.argv[1:] == ["sample"]
    if sample:
        old = json.loads(MM_ERROR_PATH.read_text(encoding="utf-8")) if MM_ERROR_PATH.exists() else {}
        if old.get("practice") is False:
            print("주의: captures/mm_error.json의 실제 장비 값을 연습 값으로 덮어쓴다. 실제 장비 결과는 sample 없이 python 3_arrival_error.py를 다시 실행해 만든다.")
        runs = []
        names, dx, dy = [f"연습 {i}번 (X {x:.0f}, Y {y:.0f})" for i, (x, y) in enumerate(SAMPLE_XY)], SAMPLE_DX, SAMPLE_DY
    else:
        names, dx, dy, runs = real_trials()
    show_compare(write_file(names, dx, dy, sample), dx, dy)
    if runs:
        show_trials(runs, dx, dy)


if __name__ == "__main__":
    main()
