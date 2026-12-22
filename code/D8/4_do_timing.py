"""D8 실습 3·5 — 실제 장비 실행마다 손으로 잰 DO 켜진 시간(s)을 예상 시간, 프로그램이 잰 시간과 나란히 captures/do_timing.csv에 저장한다.

실행: python 4_do_timing.py 25.9 25.5 25.8    실제 장비 완주 순서대로 잰 시간(s). 스톱워치나 영상으로 그리퍼가 닫히기 시작할 때부터 열리기 시작할 때까지 잰다
- pick_place_log.csv에서 실제 장비 완주 줄을 처음부터 순서대로 값에 짝지운다. 값이 더 많으면 멈춘다
- 실행할 때마다 do_timing.csv를 새로 쓴다. 값을 더 얻으면 앞의 값까지 모두 넣어 다시 실행한다
- 프로그램이 잰 시간(actual_do_on_s)은 1_pick_place.py가 켜는 호출과 끄는 호출 사이를 시계로 잰 값이다. 같은 줄에 있으면 손으로 잰 값과 나란히 본다
- 비율 = 잰 시간 ÷ 예상 시간(expected_do_on_s). 1보다 큰 만큼이 예상에 없던 가감속·기다림이다
"""

import csv
import sys
from pathlib import Path

PICK_LOG = Path("captures/pick_place_log.csv")
OUT = Path("captures/do_timing.csv")


def main() -> None:
    try:
        measured = [float(a) for a in sys.argv[1:]]
    except ValueError:
        raise SystemExit("값은 숫자(s)만 쓴다. 예: python 4_do_timing.py 25.9 25.5 25.8") from None
    if not measured:
        raise SystemExit("잰 시간(s)을 실제 장비 완주 순서대로 적으세요. 예: python 4_do_timing.py 25.9 25.5 25.8")
    if not all(0 < m < 120 for m in measured):
        raise SystemExit("잰 시간은 0보다 크고 120 s보다 짧아야 합니다. 단위가 초인지 보세요.")
    if not PICK_LOG.exists():
        raise SystemExit("captures/pick_place_log.csv가 없습니다. 실제 장비 실행(python 2_run_all.py real)을 먼저 하세요.")
    with PICK_LOG.open(encoding="utf-8", newline="") as f:
        runs = [r for r in csv.DictReader(f) if r["mode"] == "real" and r["completed"] == "true"]
    if len(measured) > len(runs):
        raise SystemExit(f"잰 값이 {len(measured)}개인데 실제 장비 완주 줄은 {len(runs)}개입니다.")
    OUT.parent.mkdir(exist_ok=True)
    rows = []
    for n, (r, m) in enumerate(zip(runs, measured), 1):
        expected = float(r["expected_do_on_s"])
        program = float(r["actual_do_on_s"]) if r.get("actual_do_on_s") else None
        rows.append(
            {
                "run": n,
                "time": r["time"],
                "expected_do_on_s": expected,
                "measured_s": m,
                "diff_s": round(m - expected, 2),
                "ratio": round(m / expected, 3),
                "program_s": "" if program is None else program,
                "hand_minus_program_s": "" if program is None else round(m - program, 2),
            }
        )
    with OUT.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("회  예상 s  프로그램 s  손 s  손−프로그램 s  손÷예상")
    for r in rows:
        program = "     —" if r["program_s"] == "" else f"{r['program_s']:6.2f}"
        gap = "      —" if r["hand_minus_program_s"] == "" else f"{r['hand_minus_program_s']:+7.2f}"
        print(f"{r['run']:2d}  {r['expected_do_on_s']:6.1f}  {program}  {r['measured_s']:4.1f}  {gap}  {r['ratio']:.3f}")
    print(f"평균 비율(손÷예상) {sum(r['ratio'] for r in rows) / len(rows):.3f}  → {OUT.as_posix()}")
    paired = [r for r in rows if r["program_s"] != ""]
    if paired:
        ratio = sum(r["program_s"] / r["expected_do_on_s"] for r in paired) / len(paired)
        spread = max(abs(r["hand_minus_program_s"]) for r in paired)
        print(f"프로그램÷예상 평균 {ratio:.3f}. 손으로 잰 값과 프로그램 값의 차이는 가장 큰 회가 {spread:.2f} s")


if __name__ == "__main__":
    main()
