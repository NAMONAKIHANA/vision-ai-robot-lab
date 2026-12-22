"""D6 t23 — 같은 픽셀에서 depth만 바꾸고 카메라 X가 얼마나 달라지는지 비교한다.

실행: python t23_depth_shift.py
"""

fx, cx = 1811.6, 640.0  # px
z = 332.7  # 기준 depth (mm)
for dz in (10.0, -10.0):
    for u in (452.9, 640.0, 827.1):
        x = (u - cx) * z / fx
        # TODO(빈칸): 기준 depth에 dz를 더한 뒤 같은 픽셀의 X를 다시 구한다.
        changed_x = (u - cx) * (z + dz) / fx
        print(f"ΔZ {dz:+.1f} mm  u {u:.1f} px  ΔX {changed_x - x:+.2f} mm")
