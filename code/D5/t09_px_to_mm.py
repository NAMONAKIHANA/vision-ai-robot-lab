"""D5 t09 — 사진 속 두 점 사이의 거리를 mm로 구한다. 4_mm_error.py 빈칸 1과 같은 줄이다.

실행: python t09_px_to_mm.py
- (u, v)는 px, Z는 mm다. 같은 px 간격도 Z가 크면(카메라에서 멀면) 더 긴 mm다.
"""

import math

fx = fy = 1811.6  # 내부 파라미터 (px). NANO-GL 실측 초점거리
cx, cy = 640.0, 512.0


def to_mm(u, v, z):  # 사진 위치 (u, v)와 Z를 카메라 기준 (X, Y) mm로 바꾼다
    return (u - cx) * z / fx, (v - cy) * z / fy


# (이름, 점 B가 점 A에서 옮겨 간 px: 가로, 세로, 두 점의 Z) — 점 A는 (400, 300)
cases = [
    ("가로 240 px, Z 325 윗면", 240, 0, 325),
    ("가로 240 px, Z 355 바닥", 240, 0, 355),
    ("대각선 240 px씩, Z 325", 240, 240, 325),
]
for name, du, dv, z in cases:
    xa, ya = to_mm(400, 300, z)
    xb, yb = to_mm(400 + du, 300 + dv, z)
    # TODO(빈칸): 두 점 사이의 거리(mm)를 쓴다. X 차이와 Y 차이를 math.hypot(가로 차이, 세로 차이)에 넣는다.
    # 사용법: math.hypot(a, b)는 √(a² + b²)를 돌려준다. 예: math.hypot(3, 4)는 5.0
    dist = ____
    print(f"{name}: {dist:.1f} mm")
