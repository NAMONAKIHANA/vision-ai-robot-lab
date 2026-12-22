"""D7 t01 — 끝단 높이는 그 자리 윗면 Z에 DOWN_MM을 더한 값이다. 2번(집는 높이)과 5번(놓는 높이)을 같은 식으로 구한다.

실행: python t01_down_z.py
"""

DOWN_MM = 50.0  # 물체 윗면에서 끝단까지 (mm). 오늘 끝단은 물체에 닿지 않는다
SAFE_Z_MM = 200.0
# 윗면 Z (mm). 놓을 곳은 그 자리에 놓은 물체의 윗면
spots = {"물체": 22.3, "놓을 곳": 40.0, "높은 물체": 185.0}

for name, top_z in spots.items():
    # TODO(빈칸): 끝단 Z = 윗면 Z + DOWN_MM
    z = top_z + DOWN_MM
    print(f"{name} 윗면 Z {top_z} mm → 끝단 Z {z:.1f} mm")
    if z >= SAFE_Z_MM:
        print("  끝단 Z가 SAFE_Z_MM 이상이라 2_move_path.py가 멈춘다")
