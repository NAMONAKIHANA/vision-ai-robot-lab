"""D6 t14 — 검출 중심이 몇 px 틀리면 베이스에서 몇 mm 틀리는지 구한다. D5의 px 오차가 D6에서 mm가 되는 식이다.

실행: python t14_mm_per_px.py
"""

cases = {  # 이름: (검출 중심 오차 px, depth Z mm, fx px)
    "1 px, 연습 Z": (1.0, 332.7, 1811.6),
    "5 px, 연습 Z": (5.0, 332.7, 1811.6),
    "5 px, 더 낮은 물체(Z가 큼)": (5.0, 358.0, 1811.6),
    "12 px, 연습 Z": (12.0, 332.7, 1811.6),
    "30 px, 연습 Z": (30.0, 332.7, 1811.6),
}

for name, (px, z, fx) in cases.items():
    # TODO(빈칸): 카메라 X 식 (u − cx) · Z / fx에서 u가 px만큼 달라지면 X가 달라지는 양. px · Z / fx.
    mm = px * z / fx
    print(f"{name}: {mm:.1f} mm")
