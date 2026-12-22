"""D7 t10 — D6 보정(offset.json)은 「목표에 더할 값」이다. 물체 X에 dx_mm를 더한 값이 보정한 X다. 2_move_path.py apply_offset()의 줄 하나다(Y는 같은 식).

실행: python t10_apply_offset.py
"""

OFFSET = {"dx_mm": -4.52, "dy_mm": -0.64}  # D6 5_make_offset.py sample이 만드는 값. 끝단이 평균 +4.52, +0.64 mm 치우쳤다는 뜻이다
TIP_ERROR = (4.52, 0.64)  # 보정 전에 끝단이 물체 중심에서 치우친 평균 (X, Y) mm. 끝단 − 물체 중심
objects = {"상자": (423.8, -34.4), "원통": (457.5, -39.1)}  # 베이스 X, Y (mm)

for name, (x, y) in objects.items():
    # TODO(빈칸): 보정한 X = 물체 X + dx_mm
    new_x = x + OFFSET["dx_mm"]
    new_y = y + OFFSET["dy_mm"]
    left_x = round(TIP_ERROR[0] + (new_x - x), 2) + 0.0  # 목표를 옮긴 만큼 끝단도 옮겨 가니, 남는 치우침 = 보정 전 치우침 + 목표를 옮긴 양
    left_y = round(TIP_ERROR[1] + (new_y - y), 2) + 0.0
    print(f"{name}: X {x} → {new_x:.2f}, Y {y} → {new_y:.2f}  남는 치우침 X {left_x:+.2f}, Y {left_y:+.2f} mm")
