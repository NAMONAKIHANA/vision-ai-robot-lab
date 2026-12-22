"""D8 실습 5 — D2→D5→D6→D7 날마다 잰 mm 오차를 한 표로 모아 오차가 어디서 줄고 어디서 남는지 본다.

실행: python 5_error_chain.py
읽는 파일: ../D2, ../D5, ../D6, ../D7의 captures/mm_error.json (그 날 오차 실습을 하면 만들어진다. 없는 날은 표에서 빠진다)
- 두 날 이상의 파일이 있어야 한다. 모두 없으면 어느 날을 먼저 실행해야 하는지 알려 주고 멈춘다
- 날마다 잰 것이 다르다. D2는 높이, D5는 물체 중심 위치(카메라→mm), D6는 끝단 위치(오프셋 적용 전), D7은 오프셋을 적용한 뒤 도착 위치다. 합하지 않고 줄 순서로 읽는다
결과: captures/error_chain.json
"""

import json
from pathlib import Path

DAYS = ("D2", "D5", "D6", "D7")


def main() -> None:
    rows = []
    for day in DAYS:
        path = Path(f"../{day}/captures/mm_error.json")
        if not path.exists() and (path.parent / "sample" / path.name).exists():
            path = path.parent / "sample" / path.name  # D2 연습 값은 captures/sample/에 있다
        if not path.exists():
            print(f"{day}  없음  ({path.as_posix()}가 없습니다. {day} 폴더에서 오차 실습을 먼저 하세요)")
            continue
        data = json.loads(path.read_text(encoding="utf-8"))
        rows.append({"day": day, "what": data["what"], "n": data["n"], "mean_abs_mm": data["mean_abs_mm"], "max_abs_mm": data["max_abs_mm"], "practice": data["practice"]})
    if len(rows) < 2:
        raise SystemExit("mm_error.json이 두 날 이상 필요합니다. 위에서 없음으로 나온 날의 폴더에서 오차 실습을 하고 다시 실행하세요.")
    print("날  n  평균|오차| mm  최대|오차| mm  무엇을 잰 값")
    scale = max(r["mean_abs_mm"] for r in rows)
    for r in rows:
        bar = "█" * max(1, round(r["mean_abs_mm"] / scale * 20))  # 평균 오차가 가장 큰 날이 20칸
        print(f"{r['day']}  {r['n']:2d}  {r['mean_abs_mm']:10.2f}  {r['max_abs_mm']:11.2f}  {r['what']}{'  (연습 값)' if r['practice'] else ''}  {bar}")
    if len({r["practice"] for r in rows}) > 1:
        print("주의: 연습 값과 실제 장비 값이 섞여 있습니다. 줄어든 크기를 실제 효과로 읽지 마세요")
    worst = max(rows, key=lambda r: r["mean_abs_mm"])
    print(f"평균 오차가 가장 큰 날: {worst['day']} ({worst['mean_abs_mm']:.2f} mm)")
    by_day = {r["day"]: r for r in rows}
    gain_pct = None
    if "D6" in by_day and "D7" in by_day:
        before, after = by_day["D6"]["mean_abs_mm"], by_day["D7"]["mean_abs_mm"]
        # TODO(빈칸): 오프셋을 적용한 뒤(D7) 평균 오차가 D6(적용 전)보다 몇 % 줄었나. 줄었으면 양수. (before - after) ÷ before × 100
        gain_pct = (before - after) / before * 100
        print(f"오프셋 효과: D6 {before:.2f} mm → D7 {after:.2f} mm  ({gain_pct:+.0f}%)")
    Path("captures").mkdir(exist_ok=True)
    Path("captures/error_chain.json").write_text(json.dumps({"rows": rows, "gain_pct": gain_pct}, ensure_ascii=False, indent=2), encoding="utf-8")
    print("저장: captures/error_chain.json")


if __name__ == "__main__":
    main()
