"""D5 실습 4 — 물체를 건드리지 않고 같은 장면을 여러 번 찍어 u, v, Z가 얼마나 흔들리는지 잰다.

같은 자리인데 값이 다르면 검출 자체의 흔들림이다. D6에서 잰 오차가 이 흔들림보다 크면 오차의 원인은 검출이 아니다.
실행: python 8_repeat_std.py add    (1_capture_scene.py → 2_pick_target.py를 실행해 target.json이 만들어진 직후. repeat.csv에 한 줄 쌓는다)
      python 8_repeat_std.py        (repeat.csv의 u, v, Z 표준편차와 mm로 바꾼 값을 본다)
      python 8_repeat_std.py reset  (repeat.csv를 지운다)
연습: python 8_repeat_std.py sample (카메라 없이 연습 값 10줄로 계산한다. 파일은 만들지 않는다)
필요: intrinsics.json (연습은 필요 없다. mm_tools.py 참고)
"""

import csv
import json
import sys
from pathlib import Path
from statistics import mean, stdev

import numpy as np

from mm_tools import load_k

REPEAT_PATH = Path("repeat.csv")
TARGET_PATH = Path("target.json")
FIELDS = ["u", "v", "z_mm"]
ERROR_PATH = Path("captures/mm_error.json")
PRACTICE_ERROR_PATH = Path("captures/sample/mm_error.json")


def read_rows() -> list[dict]:
    if not REPEAT_PATH.exists():
        return []
    with REPEAT_PATH.open(encoding="utf-8") as f:
        return [{key: float(r[key]) for key in FIELDS} for r in csv.DictReader(f)]


def practice_rows() -> list[dict]:
    """같은 장면을 10번 찍은 값. 마스크 중심은 경계 몇 픽셀만 바뀌어 0.1 px쯤, Z는 마스크 안 수만 픽셀의 중앙값이라 0.01 mm도 안 흔들린다 [추정: 실측 전]."""
    rng = np.random.default_rng(5)
    return [{"u": 637.2 + float(rng.normal(0, 0.12)), "v": 515.9 + float(rng.normal(0, 0.12)), "z_mm": 328.0 + float(rng.normal(0, 0.004))} for _ in range(10)]


def main() -> None:
    args = sys.argv[1:]
    if args and args[0] == "reset":
        REPEAT_PATH.unlink(missing_ok=True)
        print(f"{REPEAT_PATH.as_posix()}를 지웠습니다.")
        return
    if args and args[0] == "add":
        if not TARGET_PATH.exists():
            raise SystemExit("target.json이 없습니다. 1_capture_scene.py → 2_pick_target.py를 먼저 실행하세요.")
        t = json.loads(TARGET_PATH.read_text(encoding="utf-8"))
        new = not REPEAT_PATH.exists()
        with REPEAT_PATH.open("a", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            if new:
                w.writerow(FIELDS)
            w.writerow([t["u"], t["v"], t["z_mm"]])
        print(f"repeat.csv {len(read_rows())}번째 줄: u {t['u']}  v {t['v']}  Z {t['z_mm']} mm")
        return
    practice = bool(args) and args[0] == "sample"
    rows = practice_rows() if practice else read_rows()
    if len(rows) < 2:
        raise SystemExit(f"{len(rows)}줄입니다. 2줄 이상 필요합니다(10줄 권장). python 8_repeat_std.py add로 쌓으세요.")
    k = load_k(practice)
    s = {key: stdev(r[key] for r in rows) for key in FIELDS}
    z = mean(r["z_mm"] for r in rows)
    print(f"{len(rows)}회 반복  (같은 자리, 물체를 건드리지 않음){'  (연습 값)' if practice else ''}")
    print(f"u 표준편차 {s['u']:.2f} px  v 표준편차 {s['v']:.2f} px  Z 표준편차 {s['z_mm']:.3f} mm")
    shake_mm = max(s["u"] * z / k["fx"], s["v"] * z / k["fy"])
    print(f"mm로 바꾸면  X 방향 {s['u'] * z / k['fx']:.3f} mm  Y 방향 {s['v'] * z / k['fy']:.3f} mm  (Z 평균 {z:.1f} mm에서 1 px = {z / k['fx']:.3f} mm)")
    error_path = PRACTICE_ERROR_PATH if practice else ERROR_PATH
    if error_path.exists():
        e = json.loads(error_path.read_text(encoding="utf-8"))
        if shake_mm > 0:
            print(f"4_mm_error.py의 평균 |차이| {e['mean_abs_mm']} mm는 이 흔들림(큰 쪽 {shake_mm:.3f} mm)의 {e['mean_abs_mm'] / shake_mm:.0f}배")
        else:
            print("흔들림이 0이라 배수를 못 구함 (같은 자리에서 u, v가 매번 같았다)")


if __name__ == "__main__":
    main()
