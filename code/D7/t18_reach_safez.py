"""D7 t18 — 그리퍼를 달면(D8·D9) 플랜지는 손가락 끝보다 그리퍼 길이만큼 높다. 플랜지 Z가 팔이 닿는 높이를 넘는 경유점은 로봇이 가지 못하고, 그래서 SAFE_Z_MM의 위쪽 끝이 낮아진다.

실행: python t18_reach_safez.py
- 끝단이 곧게 아래 (180, 0, 0)일 때 플랜지 Z = 손가락 끝 Z + 그리퍼 길이.
- FLANGE_TOP_MM은 D3 HCR-3A 모델로 구한 값이다(실물 로봇으로 확인하지 않았다).
"""

GRIPPER_MM = 237.0  # 그리퍼 길이 예시 (몸체 177 mm + 손가락 고정구 60 mm, 실측 전)
FLANGE_TOP_MM = {"물체": 399.8, "놓을 곳": 384.6}  # 끝단이 곧게 아래일 때 플랜지가 닿는 가장 높은 Z (mm). 물체 (423.8, -34.4), 놓을 곳 (400.0, 200.0)
path = [
    ("1 물체 위", "물체", 200.0),
    ("2 집는 높이", "물체", 42.3),
    ("3 다시 물체 위", "물체", 200.0),
    ("4 놓을 곳 위", "놓을 곳", 200.0),
    ("5 놓는 높이", "놓을 곳", 60.0),
    ("6 다시 놓을 곳 위", "놓을 곳", 200.0),
]

for name, side, tip_z in path:
    flange_z = tip_z + GRIPPER_MM
    # TODO(빈칸): 플랜지 Z가 그 쪽 FLANGE_TOP_MM 이하이면 True인 식을 쓴다
    ok = flange_z <= FLANGE_TOP_MM[side]
    print(f"{name}: 손가락 끝 Z {tip_z:.1f} → 플랜지 Z {flange_z:.1f} mm", "닿는다" if ok else f"닿지 않는다 ({side} 쪽 {FLANGE_TOP_MM[side]:.1f} mm)")
print(f"SAFE_Z_MM 위쪽 끝 (그리퍼 {GRIPPER_MM:.0f} mm): {min(FLANGE_TOP_MM.values()) - GRIPPER_MM:.1f} mm")
