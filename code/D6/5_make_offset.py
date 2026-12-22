"""D6 실습 5 — 자로 잰 5회 ΔX, ΔY로 오차 파일 captures/mm_error.json과 보정값 offset.json을 만든다. D7 이후가 offset.json을 읽는다.

실행: python 5_make_offset.py          submit.py의 ERROR_DX_MM, ERROR_DY_MM와 captures/move_log.csv의 실제 장비 이동 5회로 만든다
      python 5_make_offset.py sample   연습 값으로 만든다. 결과에 practice true가 붙는다
ΔX, ΔY는 끝단 − 물체 중심이다. 평균이 +4.5 mm면 끝단이 +X 쪽으로 치우친 것이라 목표를 −4.5 mm 옮겨야 한다.
결과: captures/mm_error.json (5회 각각의 거리, 평균, 최대), offset.json (dx_mm, dy_mm: 목표에 더할 값)
../D2, ../D5의 captures/mm_error.json이 있으면 D2 높이 오차, D5 위치 오차와 나란히 보여 준다.
"""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

from submit import ERROR_DX_MM, ERROR_DY_MM

MOVE_LOG = Path("captures") / "move_log.csv"
MM_ERROR_PATH = Path("captures") / "mm_error.json"
OFFSET_PATH = Path("offset.json")
RULER_STEP_MM = 0.5  # 자 눈금. 보정으로 줄어드는 양이 이보다 작으면 보정 이동 뒤 차이를 자로 읽기 어렵다
CHAIN_PATHS = {"D2": Path("../D2/captures/mm_error.json"), "D5": Path("../D5/captures/mm_error.json")}  # 앞 날의 오차 파일
# 연습 값: D5 연습 장면 0~4번의 베이스 X, Y와 가상의 ΔX, ΔY(mm). 자로 잰 값이 아니다
SAMPLE_XY = [(423.8, -34.4), (457.5, -39.1), (463.3, -47.8), (512.0, 59.0), (484.0, 74.4)]
SAMPLE_DX = [3.2, 3.0, 5.0, 5.8, 5.6]
SAMPLE_DY = [2.3, 0.0, 1.2, -1.5, 1.2]


def trial_moves() -> list[dict]:
    """move_log.csv의 실제 장비 5회 측정 이동(kind가 trial이거나 비어 있는 줄)."""
    if not MOVE_LOG.exists():
        return []
    with MOVE_LOG.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["mode"] == "real" and (r.get("kind") or "trial") == "trial"]


def correction_mm(errors: list[float]) -> float:
    """목표에 더하면 평균 치우침이 없어지는 값(mm)."""
    # TODO(빈칸): t16과 같은 식이다. 평균에 마이너스를 붙인다. -float(np.mean(...))
    # np.mean(리스트)는 평균이다. 예: float(np.mean([1.0, 3.0]))은 2.0이다.
    return -float(np.mean(errors))


def trials(sample: bool) -> tuple[list[str], list[float], list[float]]:
    """5회의 이름, ΔX, ΔY. 실제 장비면 move_log.csv와 submit.py에서 읽는다."""
    if sample:
        return [f"연습 {i}번 (X {x:.0f}, Y {y:.0f})" for i, (x, y) in enumerate(SAMPLE_XY)], SAMPLE_DX, SAMPLE_DY
    moves = trial_moves()[-5:]
    values = ERROR_DX_MM + ERROR_DY_MM
    if len(moves) < 5 or any(v is None for v in values):
        raise SystemExit(f"실습 4의 5회 이동(move_log.csv, 지금 {len(moves)}회)과 submit.py의 ERROR_DX_MM, ERROR_DY_MM 5개씩이 먼저 필요합니다. 연습은 python 5_make_offset.py sample")
    names = [f"회{i + 1} {m['name']} (X {float(m['x_mm']):.0f}, Y {float(m['y_mm']):.0f})" for i, m in enumerate(moves)]
    return names, ERROR_DX_MM, ERROR_DY_MM


def write_files(names: list[str], dx: list[float], dy: list[float], practice: bool) -> list[float]:
    dist = [math.hypot(a, b) for a, b in zip(dx, dy)]
    rows = [{"name": n, "measured_mm": round(d, 2), "reference_mm": 0.0, "error_mm": round(d, 2)} for n, d in zip(names, dist)]
    summary = {
        "day": "D6",
        "what": "끝단을 물체 중심 위로 보낸 5회, 끝단 바로 아래와 물체 중심 표시 사이 거리(자로 잰 ΔX, ΔY의 √합). 기준은 0 mm",
        "unit": "mm",
        "practice": practice,
        "n": len(rows),
        "mean_abs_mm": round(float(np.mean(dist)), 2),
        "max_abs_mm": round(float(np.max(dist)), 2),
        "rows": rows,
    }
    offset = {"dx_mm": round(correction_mm(dx), 2), "dy_mm": round(correction_mm(dy), 2), "n": len(dx), "practice": practice}
    MM_ERROR_PATH.parent.mkdir(exist_ok=True)
    MM_ERROR_PATH.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")
    OFFSET_PATH.write_text(json.dumps(offset, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"저장: {MM_ERROR_PATH.as_posix()} (평균 {summary['mean_abs_mm']} mm, 최대 {summary['max_abs_mm']} mm), {OFFSET_PATH.as_posix()} (X {offset['dx_mm']:+.2f}, Y {offset['dy_mm']:+.2f} mm)")
    return dist


def show_expected(dx: list[float], dy: list[float], dist: list[float]) -> None:
    """같은 5곳에서 평균 치우침만 빼면 남는 거리. 0이 아니면 그만큼은 자리마다 다른 오차다."""
    cx, cy = correction_mm(dx), correction_mm(dy)
    left = [math.hypot(a + cx, b + cy) for a, b in zip(dx, dy)]
    print(f"보정 전 평균 거리 {np.mean(dist):.1f} mm → 평균 치우침을 빼면 남는 평균 거리(예상) {np.mean(left):.1f} mm, 가장 큰 회 {max(left):.1f} mm")
    if float(np.mean(dist) - np.mean(left)) < RULER_STEP_MM:
        print(f"보정으로 줄어드는 평균 거리가 자 눈금 {RULER_STEP_MM:g} mm보다 작다. 보정 이동 뒤 차이를 자로 읽기 어렵다.")


def show_chain() -> None:
    """D2, D5가 남긴 mm 오차 파일의 평균·최대를 나란히 보여 준다. 오차 사슬 표를 채우는 값이다."""
    for day, path in CHAIN_PATHS.items():
        if not path.exists() and (path.parent / "sample" / path.name).exists():
            path = path.parent / "sample" / path.name  # D2 연습 값은 captures/sample/에 있다
        if not path.exists():
            print(f"{day} 오차 파일({path.as_posix()})이 없어 비교하지 않는다.")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        print(f"{day}: {data.get('what')} — 평균 {data.get('mean_abs_mm')} mm, 최대 {data.get('max_abs_mm')} mm (연습 값: {data.get('practice')})")


def main() -> None:
    if sys.argv[1:] not in ([], ["sample"]):
        raise SystemExit("인자는 없거나 sample 하나다. python 5_make_offset.py 또는 python 5_make_offset.py sample")
    if not Path("5_make_offset.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    sample = sys.argv[1:] == ["sample"]
    names, dx, dy = trials(sample)
    dist = write_files(names, dx, dy, sample)
    show_expected(dx, dy, dist)
    show_chain()


if __name__ == "__main__":
    main()
