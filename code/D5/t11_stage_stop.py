"""D5 t11 — 일부러 망가뜨린 장면에서 1단계가 어디서 멈췄는지 판정한다. 6_inject.py 빈칸과 같은 줄이다.

실행: python t11_stage_stop.py
순서: 검출(물체를 찾았나) → 목표 고르기(TARGET 클래스가 있나) → 값(u, v, Z가 기준과 비슷한가)
"""

import math

MOVE_PX, Z_LIMIT = 20.0, 20.0  # 기준에서 이만큼(px)보다 멀리 옮겨 갔거나 Z가 이만큼(mm)보다 다르면 어긋난 것
base = {"u": 640.0, "v": 512.0, "z": 328.0}  # 아무것도 안 건드린 장면(기준)의 목표 물체


def stage(found, target):  # found: 찾은 물체 수, target: 목표 물체 {u, v, z} 또는 None
    if found == 0:
        return "검출에서 멈춤"
    if target is None:
        return "목표 고르기에서 멈춤"
    # TODO(빈칸): 목표 물체가 기준에서 MOVE_PX보다 멀리 갔거나(math.hypot(u 차이, v 차이)) Z가 Z_LIMIT보다 많이 다르면 True인 식을 쓴다. or로 잇는다.
    # 사용법: math.hypot(a, b)는 √(a² + b²)를 돌려준다. 예: math.hypot(3, 4)는 5.0. 조건 둘을 `A or B`로 이으면 하나라도 True일 때 True다.
    moved = ____
    return "값이 어긋남" if moved else "통과"


cases = [
    ("기준", 6, {"u": 640.0, "v": 512.0, "z": 328.0}),
    ("가림_절반", 5, {"u": 668.0, "v": 530.0, "z": 327.0}),
    ("가림_대부분", 5, None),
    ("어둡게", 0, None),
    ("밝게", 6, {"u": 641.5, "v": 513.0, "z": 328.4}),
    ("모르는물체", 7, {"u": 640.5, "v": 512.5, "z": 328.2}),
    ("Z만 튐", 6, {"u": 640.0, "v": 512.0, "z": 355.0}),
]
for name, found, target in cases:
    print(f"{name}: {stage(found, target)}")
