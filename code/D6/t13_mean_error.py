"""D6 t13 — 5회 ΔX, ΔY의 평균과 최대 거리를 구하고 부호가 모두 같은지 본다. 6_error_map.py의 5회 표와 같다.

실행: python t13_mean_error.py
"""

import numpy as np

dx = np.array([4.8, 5.2, 4.1, 5.5, 4.6])  # 연습 값 (mm). 자로 잰 값이 아니다
dy = np.array([-0.4, 0.3, -0.2, 0.5, 0.1])

mean_dx = dx.mean()
mean_dy = dy.mean()
dist = np.sqrt(dx ** 2 + dy ** 2)
print(f"ΔX 평균 {mean_dx:+.1f} mm  ΔY 평균 {mean_dy:+.1f} mm  최대 거리 {dist.max():.1f} mm")
# TODO(빈칸): ΔX 부호가 5회 모두 같으면 True. (dx > 0).all()과 (dx < 0).all() 중 하나라도 True이면 되므로 or로 잇는다.
# 불리언 배열 b에서 b.all()은 모두 True일 때만 True다. 예: (a > 0).all()은 a의 모든 값이 양수인지 묻는다.
same_sign = (dx > 0).all() or (dx < 0).all()
print("ΔX 부호:", "모두 같음" if same_sign else "섞여 있음")
