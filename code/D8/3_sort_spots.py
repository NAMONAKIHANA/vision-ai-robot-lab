"""D8 실습 2·3 — 분류 미션: 놓을 곳 2개를 ../D7/place.json의 by_class에 넣는다.

  상자 자리 = place.json의 단일 자리 그대로
  원통 자리 = 단일 자리에서 Y를 GAP_MM 줄인 곳
  그 밖의 클래스(판 등)는 by_class에 없다. 1_pick_place.py는 이때 단일 자리를 쓴다
실행: python 3_sort_spots.py         by_class를 만든다. 처음 실행하면 지금 place.json을 ../D7/place_single.json에 사본으로 둔다
      python 3_sort_spots.py undo    사본으로 되돌린다 (by_class가 없던 place.json)
- 실제 장비 place.json(practice false)에도 쓴다. 두 번째 자리가 실제 작업대에서 비어 있는지는 조가 눈으로 확인한다
- 두 자리 사이가 MIN_GAP_MM보다 가까우면 파일을 바꾸지 않고 멈춘다. 두 번째 자리가 ../D6/robot.json의 작업 범위 Y 밖이면 경고를 내고 저장한다(놓을 곳은 범위 X, Y 밖이어도 로봇이 간다)
"""

import json
import math
import sys
from pathlib import Path

PLACE_PATH = Path("../D7/place.json")
SINGLE_PATH = Path("../D7/place_single.json")
ROBOT_PATH = Path("../D6/robot.json")
CLASS_A, CLASS_B = "상자", "원통"  # 2_pick_target.py를 실행하면 화면에 나오는 model.pt의 클래스 이름과 같아야 한다
GAP_MM = 120.0  # 두 번째 자리를 첫 자리에서 Y 방향으로 얼마나 옮기나
MIN_GAP_MM = 50.0  # D7 SAME_SPOT_MM과 같은 값. 두 자리가 이보다 가까우면 같은 자리로 본다


def spot_of(place: dict, x_mm: float, y_mm: float) -> dict:
    return {"x_mm": round(x_mm, 1), "y_mm": round(y_mm, 1), "z_mm": place["z_mm"]}


def write_single(src: Path, dst: Path) -> None:
    """src의 place.json에서 by_class를 뺀 단일 자리를 dst에 쓴다. D7 연습 파일은 by_class가 이미 들어 있으므로, 그대로 복사하면 되돌려도 by_class가 남는다."""
    place = json.loads(src.read_text(encoding="utf-8"))
    place.pop("by_class", None)
    dst.write_text(json.dumps(place, ensure_ascii=False, indent=2), encoding="utf-8")


def main() -> None:
    if sys.argv[1:] not in ([], ["undo"]):
        raise SystemExit("python 3_sort_spots.py 또는 python 3_sort_spots.py undo 로 실행하세요.")
    if not PLACE_PATH.exists():
        raise SystemExit("../D7/place.json이 없습니다. D7 폴더에서 0_make_sample.py(연습)나 1_save_place.py(실제 장비)를 먼저 실행하세요.")
    if sys.argv[1:] == ["undo"]:
        if not SINGLE_PATH.exists():
            raise SystemExit("../D7/place_single.json이 없습니다. 되돌릴 사본이 없습니다.")
        write_single(SINGLE_PATH, PLACE_PATH)
        print("되돌림: place.json = 단일 자리 (by_class 없음)")
        return

    if not SINGLE_PATH.exists():
        write_single(PLACE_PATH, SINGLE_PATH)
        print("사본: ../D7/place_single.json (by_class를 뺀 단일 자리)")
    place = json.loads(SINGLE_PATH.read_text(encoding="utf-8"))
    place.pop("by_class", None)
    first = spot_of(place, place["x_mm"], place["y_mm"])
    # TODO(빈칸 1): 두 번째 자리의 Y. 단일 자리 Y에서 GAP_MM를 뺀 값이다(위로 가면 작업 범위 Y 위쪽 끝 350 mm를 넘기 쉽다).
    second_y = place["y_mm"] - GAP_MM
    second = spot_of(place, place["x_mm"], second_y)
    # TODO(빈칸 2): 두 자리의 X, Y 사이 거리(mm). math.dist는 점 두 개를 받는다.
    # 사용법: math.dist((x1, y1), (x2, y2))는 두 점 사이 직선 거리를 돌려준다. 예: math.dist((0, 0), (3, 4))는 5.0이다.
    gap = math.dist((first["x_mm"], first["y_mm"]), (second["x_mm"], second["y_mm"]))
    if gap < MIN_GAP_MM:
        raise SystemExit(f"두 자리 사이가 {gap:.0f} mm입니다. {MIN_GAP_MM:.0f} mm 이상이어야 합니다. 파일을 바꾸지 않았습니다.")
    if ROBOT_PATH.exists():
        y_low, y_high = json.loads(ROBOT_PATH.read_text(encoding="utf-8"))["workspace_mm"]["y"]
        if not y_low <= second["y_mm"] <= y_high:
            print(f"경고: 원통 자리 Y {second['y_mm']:.1f} mm가 작업 범위 {y_low:.0f}~{y_high:.0f} mm 밖입니다. 놓을 곳은 밖이어도 저장합니다. 그 자리의 높이와 주변이 비었는지 눈으로 확인하세요.")
    place["by_class"] = {CLASS_A: first, CLASS_B: second}
    PLACE_PATH.write_text(json.dumps(place, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"place.json by_class 저장: {CLASS_A} X {first['x_mm']} Y {first['y_mm']} / {CLASS_B} X {second['x_mm']} Y {second['y_mm']}  (두 자리 사이 {gap:.1f} mm)")
    print("by_class에 없는 클래스(예: 판)는 단일 자리를 쓴다")


if __name__ == "__main__":
    main()
