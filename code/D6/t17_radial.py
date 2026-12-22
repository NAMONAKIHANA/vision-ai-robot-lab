"""D6 t17 — 물체가 카메라 바로 아래(T_base_cam의 이동 성분 X, Y)에서 수평으로 얼마나 먼지 구한다. 6_error_map.py의 열과 같다.

실행: python t17_radial.py
"""

import numpy as np

cam_x, cam_y = 450.0, 0.0  # T_base_cam의 이동 성분 X, Y (mm). 연습 값
x = np.array([423.8, 457.5, 463.3, 512.0, 484.0])  # D5 연습 장면 0~4번의 베이스 X, Y (mm)
y = np.array([-34.4, -39.1, -47.8, 59.0, 74.4])

# TODO(빈칸): 카메라 바로 아래 점 (cam_x, cam_y)에서 각 물체까지 수평 거리. np.hypot(x 차이, y 차이).
# np.hypot(a, b)는 √(a² + b²)를 원소별로 계산한다. 예: np.hypot(np.array([3.0, 5.0]), np.array([4.0, 12.0]))은 array([5., 13.])이다.
r = np.hypot(x - cam_x, y - cam_y)
for n, d in enumerate(r):
    print(f"{n}번: 카메라 아래에서 {d:.1f} mm")
print(f"가장 먼 장면: {int(np.argmax(r))}번")
