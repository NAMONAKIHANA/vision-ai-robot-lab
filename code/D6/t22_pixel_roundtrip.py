"""D6 t22 — 픽셀을 카메라 X로 바꿨다가 되돌린다. 틀린 초점거리도 왕복 검사를 통과할까?

실행: python t22_pixel_roundtrip.py
"""

cx, z = 640.0, 332.7  # px, mm
for u in (452.9, 640.0, 827.1):
    for fx, back_fx in [(1811.6, 1811.6), (3623.2, 3623.2), (3623.2, 1811.6)]:
        x = (u - cx) * z / fx
        # TODO(빈칸): X 식을 u에 대해 푼다. 돌아올 때는 fx 대신 back_fx를 쓴다.
        # x / z는 단위가 없다. 픽셀로 바꾼 뒤 사진 중심을 더한다.
        back_u = x / z * back_fx + cx
        print(f"u {u:.1f}  fx {fx:.1f} → {back_fx:.1f}  X {x:+.1f} mm  왕복 차이 {back_u - u:+.2f} px")
