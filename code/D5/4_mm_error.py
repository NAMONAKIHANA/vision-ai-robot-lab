"""D5 실습 4 — 사진 위치(u, v, Z)를 mm로 바꾼 값이 줄자로 잰 값과 얼마나 다른지 잰다. 오차 사슬(D2 → D5 → D6 → D7 → D9)의 D5 값이다.

물체 중심을 작업대 위 줄자 눈금 점에 놓고 찍어 target.json을 얻는다. 점마다 줄자 위치(x, y mm)를 같이 적는다.
점 사이 거리는 카메라가 어느 쪽을 보든 같으므로, 사진에서 구한 거리와 줄자 거리를 비교한다(로봇 베이스 좌표가 없어도 된다).
실행: python 4_mm_error.py add 이름 x_mm y_mm   (2_pick_target.py를 실행해 target.json이 만들어진 직후. mm_points.csv에 한 줄 쌓는다)
      python 4_mm_error.py                       (점 3개 이상. 모든 점 쌍의 거리 차이를 계산해 captures/mm_error.json을 만든다)
      python 4_mm_error.py reset                 (mm_points.csv를 지운다)
연습: python 4_mm_error.py sample                (카메라 없이 연습 점 5개로 계산한다. captures/sample/mm_error.json에 practice: true로 저장한다)
필요: intrinsics.json (code/D6 python 1_save_intrinsics.py가 만든다. 연습은 필요 없다)
결과: 화면에 점 쌍마다 사진 거리, 줄자 거리, 차이(mm), captures/mm_error.json, mm_points.csv
"""

import csv
import itertools
import json
import math
import sys
from pathlib import Path

from mm_tools import load_k, to_mm

POINTS_PATH = Path("mm_points.csv")
TARGET_PATH = Path("target.json")
OUT_PATH = Path("captures/mm_error.json")
PRACTICE_OUT_PATH = Path("captures/sample/mm_error.json")
FIELDS = ["name", "x_mm", "y_mm", "u", "v", "z_mm"]
# 연습 점: 줄자 눈금 5곳. 카메라 높이 355 mm에서 사진에 담기는 범위가 가로 251 mm × 세로 201 mm라 p2를 사진 가운데에 두고 가로 80 mm 간격 3개(p1 p2 p3), 세로 60 mm 간격 3개(p4 p2 p5)로 잡는다.
# 상자(높이 30 mm)를 눈금에 ±1 mm쯤 어긋나게 놓았고, 마스크가 옆면까지 덮은 경우를 계산한 값이다 [추정: 실측 아님]. 가운데에서 먼 점일수록 마스크 중심이 가운데 쪽으로 밀려 u가 줄어 보인다.
PRACTICE_POINTS = [
    {"name": "p1", "x_mm": 0.0, "y_mm": 0.0, "u": 206.1, "v": 510.3, "z_mm": 321.0},
    {"name": "p2", "x_mm": 80.0, "y_mm": 0.0, "u": 637.2, "v": 515.9, "z_mm": 328.0},
    {"name": "p3", "x_mm": 160.0, "y_mm": 0.0, "u": 1060.8, "v": 514.0, "z_mm": 335.1},
    {"name": "p4", "x_mm": 80.0, "y_mm": 60.0, "u": 636.6, "v": 828.1, "z_mm": 330.9},
    {"name": "p5", "x_mm": 80.0, "y_mm": -60.0, "u": 641.8, "v": 185.7, "z_mm": 325.0},
]


def read_points() -> list[dict]:
    if not POINTS_PATH.exists():
        return []
    with POINTS_PATH.open(encoding="utf-8") as f:
        return [{"name": r["name"], **{key: float(r[key]) for key in FIELDS[1:]}} for r in csv.DictReader(f)]


def add_point(name: str, x_mm: float, y_mm: float) -> None:
    """target.json의 (u, v, Z)와 줄자 위치를 mm_points.csv에 쌓는다. 같은 이름이 있으면 바꾼다."""
    if not TARGET_PATH.exists():
        raise SystemExit("target.json이 없습니다. 목표 물체를 점 위에 놓고 1_capture_scene.py → 2_pick_target.py를 먼저 실행하세요.")
    t = json.loads(TARGET_PATH.read_text(encoding="utf-8"))
    points = [p for p in read_points() if p["name"] != name]
    points.append({"name": name, "x_mm": x_mm, "y_mm": y_mm, "u": t["u"], "v": t["v"], "z_mm": t["z_mm"]})
    with POINTS_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(points)
    print(f"{name}: 줄자 ({x_mm:g}, {y_mm:g}) mm  사진 u {t['u']}  v {t['v']}  Z {t['z_mm']} mm  → {POINTS_PATH.as_posix()} ({len(points)}점)")


def pair_rows(points: list[dict], k: dict) -> list[dict]:
    """모든 점 쌍에서 (사진으로 구한 거리, 줄자 거리, 차이)를 구한다."""
    rows = []
    for a, b in itertools.combinations(points, 2):
        xa, ya = to_mm(a["u"], a["v"], a["z_mm"], k)
        xb, yb = to_mm(b["u"], b["v"], b["z_mm"], k)
        # TODO(빈칸 1): 사진에서 구한 두 점 사이 거리(mm)를 쓴다. t09와 같은 줄이다.
        # 사용법: math.hypot(a, b)는 √(a² + b²)를 돌려준다. 예: math.hypot(3, 4)는 5.0
        measured = ____
        reference = math.hypot(a["x_mm"] - b["x_mm"], a["y_mm"] - b["y_mm"])  # 줄자로 잰 거리
        # TODO(빈칸 2): 오차(mm)를 쓴다. 사진에서 구한 거리에서 줄자 거리를 뺀다.
        error = ____
        rows.append({"name": f"{a['name']}-{b['name']}", "measured_mm": round(measured, 2), "reference_mm": round(reference, 2), "error_mm": round(error, 2)})
    return rows


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "add":
        if len(args) != 4:
            raise SystemExit("사용법: python 4_mm_error.py add 이름 x_mm y_mm   예: python 4_mm_error.py add p1 0 0")
        add_point(args[1], float(args[2]), float(args[3]))
        return
    if args and args[0] == "reset":
        POINTS_PATH.unlink(missing_ok=True)
        print(f"{POINTS_PATH.as_posix()}를 지웠습니다.")
        return
    practice = bool(args) and args[0] == "sample"
    points = PRACTICE_POINTS if practice else read_points()
    if len(points) < 3:
        raise SystemExit(f"점이 {len(points)}개입니다. 3개 이상 필요합니다(5개 권장). python 4_mm_error.py add 이름 x_mm y_mm로 쌓으세요.")

    k = load_k(practice)
    rows = pair_rows(points, k)
    print("점 쌍   사진 거리(mm)  줄자 거리(mm)  차이(mm)")
    for r in rows:
        print(f"{r['name']:6s} {r['measured_mm']:12.2f} {r['reference_mm']:13.2f} {r['error_mm']:+9.2f}")
    errors = [abs(r["error_mm"]) for r in rows]
    # 점마다 사진 가운데(광축)에서 얼마나 먼지. 가운데에서 멀수록 물체 옆면이 보이고 마스크 중심이 가운데 쪽으로 밀리기 쉽다
    off_axis = [{"name": p["name"], "off_axis_mm": round(math.hypot(*to_mm(p["u"], p["v"], p["z_mm"], k)), 1)} for p in points]
    print("점   사진 가운데에서(mm):", "  ".join(f"{p['name']} {p['off_axis_mm']:g}" for p in off_axis))
    worst = max(rows, key=lambda r: abs(r["error_mm"]))
    print(f"가장 큰 차이: {worst['name']} {worst['error_mm']:+.2f} mm")
    result = {
        "day": "D5",
        "what": "물체 중심 (u, v, Z)를 mm로 바꾼 점 사이 거리와 줄자로 잰 점 사이 거리의 차이",
        "unit": "mm",
        "practice": practice,
        "n": len(rows),
        "mean_abs_mm": round(sum(errors) / len(errors), 2),
        "max_abs_mm": round(max(errors), 2),
        "rows": rows,
        "points": off_axis,
    }
    out_path = PRACTICE_OUT_PATH if practice else OUT_PATH
    out_path.parent.mkdir(parents=True, exist_ok=True)
    out_path.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"점 {len(points)}개, 쌍 {len(rows)}개: 평균 |차이| {result['mean_abs_mm']} mm, 최대 {result['max_abs_mm']} mm{'  (연습 값)' if practice else ''}")
    print("저장:", out_path.as_posix())


if __name__ == "__main__":
    main()
