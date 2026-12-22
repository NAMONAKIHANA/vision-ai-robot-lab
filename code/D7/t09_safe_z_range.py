"""D7 t09 — SAFE_Z_MM은 가장 높은 물건 윗면에서 DOWN_MM만큼 내려간 끝단보다 높고, robot.json 작업 범위 Z 위쪽 끝을 넘으면 안 된다. t01의 윗면 Z + DOWN_MM 식과 Z 위쪽 끝 이하 비교를 합친 조건으로, 조 설정 SAFE_Z_MM을 정할 때 쓴다.

실행: python t09_safe_z_range.py
"""

Z_TOP_MM = 400.0  # robot.json workspace_mm.z 위쪽 끝 (연습 값, mm)
TALLEST_TOP_Z_MM = 120.0  # 작업대 위 가장 높은 물건 윗면의 Z. 연습용 예시 값이다. 우리 조는 직접 잰다
DOWN_MM = 50.0

# 가장 높은 물건 윗면 Z는 조마다 다르다. 이 값은 연습용이다.
print(f"가장 높은 물건 윗면 Z {TALLEST_TOP_Z_MM:.0f} mm, DOWN_MM {DOWN_MM:.0f} mm, Z 위쪽 끝 {Z_TOP_MM:.0f} mm")
for safe_z in (120.0, 150.0, 160.0, 200.0, 450.0):
    # TODO(빈칸): (TALLEST_TOP_Z_MM + DOWN_MM)보다 높고 Z_TOP_MM 이하이면 True인 식을 쓴다. 비교 하나로 이어 쓸 수 있다.
    ok = TALLEST_TOP_Z_MM + DOWN_MM < safe_z <= Z_TOP_MM
    print(f"SAFE_Z_MM {safe_z:.0f} mm:", "쓸 수 있다" if ok else "쓰지 못한다")
