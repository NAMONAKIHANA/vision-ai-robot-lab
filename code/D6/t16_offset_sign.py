"""D6 t16 — 자로 잰 ΔX, ΔY(끝단 − 물체 중심)의 평균에서 목표에 더할 보정값을 구한다. 5_make_offset.py의 빈칸과 같은 줄이다.

실행: python t16_offset_sign.py
"""

import numpy as np

dx = np.array([4.8, 5.2, 4.1, 5.5, 4.6])  # 연습 값 (mm). 자로 잰 값이 아니다
dy = np.array([-0.4, 0.3, -0.2, 0.5, 0.1])

# TODO(빈칸): 끝단이 +X 쪽으로 4.8 mm 평균 치우쳤으면 목표를 −X 쪽으로 옮겨야 한다. 평균에 마이너스를 붙인다. np.mean을 쓴다.
# np.mean(배열)은 평균이다. 예: np.mean(np.array([1.0, 3.0]))은 2.0이다.
offset_x = -np.mean(dx)
offset_y = -np.mean(dy)
print(f"보정값 X {offset_x:+.1f} mm  Y {offset_y:+.1f} mm")
print(f"목표 X 423.8 → {423.8 + offset_x:.1f},  Y -34.4 → {-34.4 + offset_y:.1f}")
