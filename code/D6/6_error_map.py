"""D6 실습 4 — 5회 오차를 물체 자리별 표로 만들고, 카메라 바로 아래에서 멀수록 오차가 커지는지 본다.

실행: python 6_error_map.py          submit.py의 ERROR_DX_MM, ERROR_DY_MM, HEIGHT_RULER_MM, captures/move_log.csv 실제 장비 이동 5회, T_base_cam.json을 읽는다
      python 6_error_map.py sample   연습 값으로 돈다 (실습 4의 이동 전에 표 모양을 본다)
카메라 바로 아래 = T_base_cam의 이동 성분 X, Y. 모든 자리에 같은 양이 더해진 오차(이동 성분 t, 카메라 기울기, cx·cy)는 5_make_offset.py 보정으로 지워진다. 이 점에서 멀수록 커지는 오차(fx·fy, 카메라 Z축 둘레 회전)는 보정으로 못 지운다.
결과: captures/error_map.csv
submit.py에 같은 자리 반복, 높이 50 mm, 보정 이동 값을 넣었으면 그 요약도 이어서 출력한다.
"""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

from submit import (
    ERROR_DX_MM,
    ERROR_DY_MM,
    HEIGHT_RULER_MM,
    LOW_DX_MM,
    LOW_DY_MM,
    OFFSET_DX_MM,
    OFFSET_DY_MM,
    PASS_LIMIT_MM,
    REPEAT_DX_MM,
    REPEAT_DY_MM,
)

OUT_PATH = Path("captures") / "error_map.csv"
MOVE_LOG = Path("captures") / "move_log.csv"
MAX_ERROR_MM = 200.0  # 이보다 크면 잘못 옮겨 적은 값으로 보고 요약에서 뺀다
SLOPE_NOTE_MM = 1.0  # 카메라에서 100 mm 멀어질 때 거리가 이만큼 이상 커지면 「자리에 따라 다르다」고 본다. 참고값이다(강사가 정한 기준이 아니다)
BIAS_SHARE = 0.7  # 평균 치우침의 크기가 평균 거리의 이 비율 이상이면 오차가 한 방향으로 몰렸다고 본다. 참고값이다
RULER_STEP_MM = 0.5  # 자 눈금. 5회 거리 차가 이 값의 2배보다 작으면 모양을 가릴 수 없다
# 연습 값: D5 연습 장면 0~4번의 베이스 X, Y, 가상의 ΔX, ΔY, 줄자로 잰 끝단 높이(mm). 5_make_offset.py의 연습 값과 같다. 자로 잰 값이 아니다
SAMPLE_XY = [(423.8, -34.4), (457.5, -39.1), (463.3, -47.8), (512.0, 59.0), (484.0, 74.4)]
SAMPLE_DX = [3.2, 3.0, 5.0, 5.8, 5.6]
SAMPLE_DY = [2.3, 0.0, 1.2, -1.5, 1.2]
SAMPLE_HEIGHT = [101.0, 99.5, 100.5, 99.0, 100.0]
SAMPLE_CAMERA_XY = (450.0, 0.0)
SAMPLE_WORKSPACE = {"x": [250.0, 750.0], "y": [-350.0, 350.0]}


def trial_moves() -> list[dict]:
    """move_log.csv의 실제 장비 5회 측정 이동(kind가 trial이거나 비어 있는 줄)."""
    if not MOVE_LOG.exists():
        return []
    with MOVE_LOG.open(encoding="utf-8", newline="") as f:
        return [r for r in csv.DictReader(f) if r["mode"] == "real" and (r.get("kind") or "trial") == "trial"]


def margin_mm(row: dict, workspace: dict) -> float:
    """목표 X, Y에서 작업 범위 네 가장자리까지 남은 거리 중 가장 작은 값."""
    x, y = float(row["x_mm"]), float(row["y_mm"])
    (x0, x1), (y0, y1) = workspace["x"], workspace["y"]
    return min(x - x0, x1 - x, y - y0, y1 - y)


def read_inputs(sample: bool) -> dict:
    """회마다 목표 X, Y, ΔX, ΔY, 높이 오차와 카메라 X, Y, 작업 범위."""
    if sample:
        return {"xy": SAMPLE_XY, "dx": SAMPLE_DX, "dy": SAMPLE_DY, "dz": [h - 100.0 for h in SAMPLE_HEIGHT], "cam": SAMPLE_CAMERA_XY, "workspace": SAMPLE_WORKSPACE}
    moves = trial_moves()[-5:]
    values = ERROR_DX_MM + ERROR_DY_MM + HEIGHT_RULER_MM
    if len(moves) < 5 or any(v is None for v in values):
        raise SystemExit(f"실습 4의 5회 이동(move_log.csv, 지금 {len(moves)}회)과 submit.py의 ERROR_DX_MM, ERROR_DY_MM, HEIGHT_RULER_MM 5개씩이 먼저 필요합니다. 연습은 python 6_error_map.py sample")
    t = json.loads(Path("T_base_cam.json").read_text(encoding="utf-8"))["T_base_cam"]
    robot = json.loads(Path("robot.json").read_text(encoding="utf-8"))
    return {
        "xy": [(float(m["x_mm"]), float(m["y_mm"])) for m in moves],
        "dx": ERROR_DX_MM,
        "dy": ERROR_DY_MM,
        "dz": [h - float(m["clearance_mm"]) for h, m in zip(HEIGHT_RULER_MM, moves)],
        "cam": (t[0][3], t[1][3]),
        "workspace": robot["workspace_mm"],
    }


def radial_mm(xy: list[tuple[float, float]], cam: tuple[float, float]) -> np.ndarray:
    return np.array([math.hypot(x - cam[0], y - cam[1]) for x, y in xy])


def slope_per_100mm(r: np.ndarray, dist: np.ndarray) -> float:
    """카메라에서 100 mm 멀어질 때 거리가 얼마나 커지는지(mm)."""
    # TODO(빈칸): r(가로)와 dist(세로)에 직선을 맞춰 기울기를 구한다. np.polyfit(r, dist, 1)[0]에 100을 곱한다.
    # np.polyfit(x, y, 1)은 직선 y = a·x + b를 맞춰 [a, b] 배열을 돌려준다. [0]이 기울기 a다. 예: np.polyfit(xs, ys, 1)[0].
    return float(np.polyfit(r, dist, 1)[0] * 100)


def write_csv(rows: list[list]) -> None:
    OUT_PATH.parent.mkdir(exist_ok=True)
    with OUT_PATH.open("w", encoding="utf-8", newline="") as f:
        w = csv.writer(f)
        w.writerow(["trial", "x_mm", "y_mm", "radial_mm", "edge_margin_mm", "dx_mm", "dy_mm", "dist_mm", "dz_mm"])
        w.writerows(rows)


def filled(*lists: list) -> bool:
    """자로 잰 값이 모두 숫자로 채워졌는지(비어 있거나 터무니없이 크면 False)."""
    return all(isinstance(v, (int, float)) and abs(v) <= MAX_ERROR_MM for values in lists for v in values)


def reading_lines(dx: list[float], dy: list[float], dist: np.ndarray, slope: float) -> list[str]:
    """5회 거리의 모양을 읽는 줄. 평균 치우침의 크기과 카메라에서 멀수록 커지는 정도."""
    bias = math.hypot(float(np.mean(dx)), float(np.mean(dy)))
    share = bias / float(np.mean(dist)) if np.mean(dist) > 0 else 0.0
    lines = [f"평균 치우침 ΔX {np.mean(dx):+.1f}  ΔY {np.mean(dy):+.1f} → 크기 {bias:.1f} mm = 평균 거리의 {share * 100:.0f}% (보정 전의 비율, 감소율 아님)"]
    if float(np.max(dist) - np.min(dist)) < 2 * RULER_STEP_MM:
        return lines + [f"5회 거리 차가 자 눈금 {RULER_STEP_MM:g} mm의 2배보다 작아 자리에 따른 모양을 가릴 수 없다"]
    lines.append("한 방향으로 치우침: 이동 성분 t, 카메라 기울기(R의 X·Y축), cx·cy를 의심" if share >= BIAS_SHARE else f"치우침이 거리의 {BIAS_SHARE * 100:.0f}%보다 작다: 자리마다 오차의 방향이 다른지 확인한다")
    lines.append(f"멀수록 커진다(기울기 {slope:+.1f} mm / 100 mm, 참고 기준 {SLOPE_NOTE_MM:g}): fx·fy, 카메라 Z축 둘레 회전(R)을 의심. 보정으로 못 지운다" if abs(slope) >= SLOPE_NOTE_MM else f"멀수록 커지는 모양은 약하다(기울기 {slope:+.1f} mm / 100 mm, 참고 기준 {SLOPE_NOTE_MM:g})")
    return lines


def show_summary(dist: np.ndarray, sample: bool) -> None:
    """실제 장비 값일 때만: 5회 평균·최대와 통과 기준, 같은 자리 반복·높이 50 mm·보정 이동 요약."""
    if sample:
        return
    print(f"ΔX 평균 {np.mean(ERROR_DX_MM):+.1f} mm  ΔY 평균 {np.mean(ERROR_DY_MM):+.1f} mm  평균 거리 {np.mean(dist):.1f} mm  최대 거리 {np.max(dist):.1f} mm")
    limit = PASS_LIMIT_MM
    if isinstance(limit, (int, float)) and limit > 0:
        over = int(np.sum(dist > limit))
        print(f"통과 기준 {limit} mm: 5회 중 넘은 회 {over}회" + (" → 모두 이내" if over == 0 else ""))
    if filled(REPEAT_DX_MM, REPEAT_DY_MM):
        print(f"같은 자리 3회 흔들림: ΔX 범위 {max(REPEAT_DX_MM) - min(REPEAT_DX_MM):.1f} mm  ΔY 범위 {max(REPEAT_DY_MM) - min(REPEAT_DY_MM):.1f} mm (큰 값 − 작은 값)")
    if filled(LOW_DX_MM, LOW_DY_MM):
        low = sum(math.hypot(a, b) for a, b in zip(LOW_DX_MM, LOW_DY_MM)) / 2
        print(f"5회째 자리: 높이 100 mm에서 거리 {dist[4]:.1f} mm → 50 mm에서 평균 {low:.1f} mm")
    if filled(OFFSET_DX_MM, OFFSET_DY_MM):
        after = [math.hypot(a, b) for a, b in zip(OFFSET_DX_MM, OFFSET_DY_MM)]
        print("회 1~3 거리 보정 전 → 후: " + "  ".join(f"{b:.1f} → {a:.1f}" for b, a in zip(dist[:3], after)) + f"  (평균 {np.mean(dist[:3]):.1f} → {np.mean(after):.1f} mm)")


def main() -> None:
    if sys.argv[1:] not in ([], ["sample"]):
        raise SystemExit("인자는 없거나 sample 하나다. python 6_error_map.py 또는 python 6_error_map.py sample")
    if not Path("6_error_map.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    data = read_inputs(sys.argv[1:] == ["sample"])
    r = radial_mm(data["xy"], data["cam"])
    dist = np.array([math.hypot(a, b) for a, b in zip(data["dx"], data["dy"])])
    rows = []
    print("회  목표 X  목표 Y  카메라 아래에서  가장자리까지     ΔX     ΔY   거리     ΔZ")
    for i, ((x, y), dx, dy, dz) in enumerate(zip(data["xy"], data["dx"], data["dy"], data["dz"])):
        edge = margin_mm({"x_mm": x, "y_mm": y}, data["workspace"])
        rows.append([i + 1, x, y, round(r[i], 1), round(edge, 1), dx, dy, round(dist[i], 1), round(dz, 1)])
        print(f"{i + 1}  {x:7.1f} {y:7.1f} {r[i]:14.1f} {edge:12.1f} {dx:6.1f} {dy:6.1f} {dist[i]:6.1f} {dz:6.1f}")
    write_csv(rows)
    slope = slope_per_100mm(r, dist)
    print(f"카메라에서 100 mm 멀어질 때 거리 {slope:+.1f} mm  (상관계수 r = {np.corrcoef(r, dist)[0, 1]:+.2f})")
    for line in reading_lines(data["dx"], data["dy"], dist, slope):
        print("읽는 법: " + line)
    print(f"ΔZ 평균 {np.mean(data['dz']):+.1f} mm: 0에서 멀면 z_mm나 CLEARANCE_MM, 끝단 길이 설정(TCP)을 본다")
    show_summary(dist, sys.argv[1:] == ["sample"])
    print("저장:", OUT_PATH.as_posix())


if __name__ == "__main__":
    main()
