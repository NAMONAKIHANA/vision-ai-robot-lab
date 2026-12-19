"""D9 4_mm_chain — D2, D5, D6, D7, D9가 남긴 mm 오차 파일을 한 표로 모아 어느 단계의 오차가 가장 큰지 본다.

실행: python 4_mm_chain.py
읽는 파일: ../D2/captures/mm_error.json, ../D5/captures/mm_error.json, ../D6/captures/mm_error.json, ../D7/captures/mm_error.json, captures/mm_error.json
- 각 날 폴더에서 captures/mm_error.json을 먼저 읽고 없으면 captures/sample/mm_error.json(그 날 연습 값)을 읽는다. D9는 실제 장비 값만 만든다. 파일의 practice가 true이면 어느 파일이든 표에 「연습」이라고 적는다. 둘 다 없으면 「없음」이다
- 파일 모양: {"day", "what", "unit", "practice", "n", "mean_abs_mm", "max_abs_mm", "rows": [...]}. 각 날의 mm 오차 스크립트가 만든다
- D2는 높이(Z)의 오차이고 D5, D6, D7, D9는 작업대 위 위치(X, Y)의 오차다. 같은 mm지만 방향이 달라 더하지 않는다. 위치 오차끼리만 어느 단계가 큰지 견준다
결과: captures/mm_chain.json = {"stages": [...], "missing": [...], "largest": 단계 이름, "largest_xy": 위치 오차 중 가장 큰 단계, "practice_mixed": bool}
"""

import json
from pathlib import Path

STEPS = (  # (단계 이름, 파일을 찾을 폴더, 높이 오차인가)
    ("D2", Path("../D2"), True),
    ("D5", Path("../D5"), False),
    ("D6", Path("../D6"), False),
    ("D7", Path("../D7"), False),
    ("D9", Path("."), False),
)


def read_stage(name: str, folder: Path, is_height: bool) -> dict | None:
    """그 단계의 mm_error.json. 실제 장비 파일이 먼저, 없으면 연습 파일. 둘 다 없으면 None."""
    for path in (folder / "captures/mm_error.json", folder / "captures/sample/mm_error.json"):
        if path.exists():
            data = json.loads(path.read_text(encoding="utf-8"))
            return {
                "day": name,
                "what": data["what"],
                "n": data["n"],
                "mean_abs_mm": data.get("mean_radial_mm", data["mean_abs_mm"]),  # D9는 X, Y 축별 평균이 따로 있다. D5~D7과 같은 평면 오차 평균으로 견준다
                "max_abs_mm": data.get("max_radial_mm", data["max_abs_mm"]),
                "practice": bool(data["practice"]),
                "demo": data.get("demo"),  # D9 mm_error.json만 있다. 어느 시연으로 만든 값인지 submit.py가 본다
                "source": "연습" if data["practice"] else "실제 장비",
                "height": is_height,
            }
    return None


def main() -> None:
    stages, missing = [], []
    for name, folder, is_height in STEPS:
        stage = read_stage(name, folder, is_height)
        if stage:
            stages.append(stage)
        else:
            missing.append(name)
    if not stages:
        raise SystemExit("mm_error.json이 하나도 없습니다. 각 날 폴더에서 mm 오차 스크립트를 먼저 실행하세요 (D9는 python 3_mm_error.py).")

    print("단계  n   평균 절대(mm)  최대(mm)  자료    재는 것")
    by_day = {s["day"]: s for s in stages}
    for name, _, _ in STEPS:
        s = by_day.get(name)
        if s:
            print(f"{s['day']:<5} {s['n']:<3} {s['mean_abs_mm']:>12.2f} {s['max_abs_mm']:>9.2f}  {s['source']:<4}  {s['what']}")
        else:
            print(f"{name:<5} 없음 — 그 날 폴더에서 mm 오차 스크립트를 실행한 뒤 다시 실행하세요")

    xy = [s for s in stages if not s["height"]]
    largest = max(stages, key=lambda s: s["mean_abs_mm"])["day"]
    lab_xy = [s for s in xy if not s["practice"]] or xy  # 연습 값이 섞여도 가장 큰 단계는 실제 장비 값만으로 고른다
    largest_xy = max(lab_xy, key=lambda s: s["mean_abs_mm"])["day"] if lab_xy else ""
    mixed = any(s["practice"] for s in stages)
    print("D2는 높이(Z) 오차, 나머지는 작업대 위 위치(X, Y) 오차라 서로 더하지 않는다.")
    if largest_xy:
        print(f"위치 오차가 가장 큰 단계(평균 절대 기준): {largest_xy}")
    if mixed:
        print("연습 값이 섞여 있다. 보고서에는 실제 장비 값만 쓴다. 가장 큰 단계는 실제 장비 값만으로 골랐다.")
    out = {"stages": stages, "missing": missing, "largest": largest, "largest_xy": largest_xy, "practice_mixed": mixed}
    Path("captures").mkdir(exist_ok=True)
    Path("captures/mm_chain.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print("저장: captures/mm_chain.json")


if __name__ == "__main__":
    main()
