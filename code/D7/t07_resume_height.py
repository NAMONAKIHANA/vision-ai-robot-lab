"""D7 t07 — 중간에 멈춘 뒤 다시 실행하면 require_home이 지금 X, Y에서 곧게 올린 뒤 홈 포즈로 관절 이동시키고 멈춘다. 끝단이 SAFE_Z_MM보다 낮으면 먼저 올리는 것이 안전하다. 올리는 일은 강사와 펜던트로 한다. 여기서는 판정만 해 본다.

실행: python t07_resume_height.py
"""

SAFE_Z_MM = 200.0
# 멈춘 자리의 끝단 Z (mm)
stopped = {
    "2번 집는 높이에서": 72.3,
    "3번으로 올라가는 중": 130.0,
    "4번 놓을 곳 위에서": 200.0,
    "6번 다시 놓을 곳 위에서": 200.0,
}

# TODO(빈칸): 끝단 Z가 SAFE_Z_MM 이상인 자리만 남기는 조건을 쓴다.
ready = [where for where, z in stopped.items() if z >= SAFE_Z_MM]
for where, z in stopped.items():
    print(f"{where} 멈춤 (Z {z:.1f} mm):", "바로 다시 실행해도 된다" if where in ready else "먼저 SAFE_Z_MM까지 올린다")
