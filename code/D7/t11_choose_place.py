"""D7 t11 — 클래스(물체 이름)마다 놓을 곳이 따로 있으면 그 자리로, 없으면 공통 놓을 곳으로 간다. 2_move_path.py choose_place()의 조건이다.

실행: python t11_choose_place.py
"""

common = (700.0, 0.0)  # 공통 놓을 곳 X, Y (mm)
by_class = {"상자": (400.0, 200.0), "원통": (400.0, -200.0)}  # place.json의 by_class

for name in ("상자", "원통", "원판", "원"):  # 원판은 클래스 목록에 없는 이름, 원은 「원통」을 잘못 적은 이름
    # TODO(빈칸): by_class에 name이 들어 있으면 True인 조건
    # 참고: 키 in 딕셔너리는 그 키가 있으면 True다. 예: "a" in {"a": 1} → True, "b" in {"a": 1} → False
    if name in by_class:
        spot, kind = by_class[name], "전용"
    else:
        spot, kind = common, "공통"
    print(f"{name}: {kind} 놓을 곳 X {spot[0]}, Y {spot[1]}")
