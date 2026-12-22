"""D7 — 로봇과 카메라 없이 연습할 때 쓸 파일을 만든다. 실제 장비 값이 아니다.

  place.json              놓을 곳 파일
    x_mm, y_mm            공통 놓을 곳 중심의 베이스 X, Y
    z_mm                  그 자리에 놓은 물체 윗면의 베이스 Z. 끝단은 이보다 DOWN_MM 위까지 내려간다
    by_class              클래스(물체 이름)마다 따로 정한 놓을 곳. 이름이 없는 클래스는 공통 놓을 곳으로 간다
  ../D6/offset.json       D6 보정(dx_mm, dy_mm). D6에서 python 5_make_offset.py sample을 이미 실행했으면 만들지 않는다
"practice": true가 붙는다. 이 값으로는 실제 로봇을 움직이지 않는다(2_move_path.py가 거부한다).
D6 연습 파일(../D6에서 0_make_sample.py, 2_to_base.py)과 함께 쓴다.
실행: python 0_make_sample.py
실제 장비 값으로 만든 place.json("practice"가 false)이 이미 있으면 덮어쓰지 않는다.
"""

import json
from pathlib import Path

PLACE_PATH = Path("place.json")
OFFSET_PATH = Path("../D6/offset.json")
PRACTICE = {
    "practice": True,
    "name": "놓을 곳",
    "x_mm": 400.0,
    "y_mm": 200.0,
    "z_mm": 40.0,
    "by_class": {
        "상자": {"x_mm": 400.0, "y_mm": 200.0, "z_mm": 40.0},
        "원통": {"x_mm": 400.0, "y_mm": -200.0, "z_mm": 40.0},
    },
}
PRACTICE_OFFSET = {"dx_mm": -4.52, "dy_mm": -0.64, "n": 5, "practice": True}  # D6 5_make_offset.py sample이 만드는 값과 같다. 자로 잰 값이 아니다


def main() -> None:
    if not Path("0_make_sample.py").exists():
        raise SystemExit("터미널이 code/D7 폴더가 아닙니다. cd code/D7로 옮긴 뒤 다시 실행하세요.")
    if PLACE_PATH.exists() and json.loads(PLACE_PATH.read_text(encoding="utf-8")).get("practice") is not True:
        print("그대로 둠: place.json (실제 장비 값 파일)")
    else:
        PLACE_PATH.write_text(json.dumps(PRACTICE, ensure_ascii=False, indent=2), encoding="utf-8")
        print("연습 파일 저장: place.json (공통 놓을 곳 + 상자, 원통 놓을 곳)")
    if OFFSET_PATH.exists():
        print("그대로 둠: ../D6/offset.json")
    elif OFFSET_PATH.parent.exists():
        OFFSET_PATH.write_text(json.dumps(PRACTICE_OFFSET, ensure_ascii=False, indent=2), encoding="utf-8")
        print("연습 파일 저장: ../D6/offset.json (D6 5_make_offset.py sample 값. 실제 장비에서는 D6 5_make_offset.py가 덮어쓴다)")
    else:
        print("../D6 폴더가 없어 offset.json은 만들지 않았다. code/D7을 code/D6 옆에 두세요.")


if __name__ == "__main__":
    main()
