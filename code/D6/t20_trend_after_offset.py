"""D6 t20 — 카메라 바로 아래에서 멀수록 오차가 커지는 경향(100 mm당 기울기)이 평균 보정 뒤에도 남는지 본다. 6_error_map.py의 기울기 줄과 같은 계산이다.

실행: python t20_trend_after_offset.py
"""

import numpy as np

cam_x, cam_y = 450.0, 0.0  # T_base_cam의 이동 성분 X, Y (mm). 연습 값
xy = np.array([(423.8, -34.4), (457.5, -39.1), (463.3, -47.8), (512.0, 59.0), (484.0, 74.4)])  # 5회 물체 X, Y (mm). 연습 값
d = np.array([[3.2, 2.3], [3.0, 0.0], [5.0, 1.2], [5.8, -1.5], [5.6, 1.2]])  # 5회 ΔX, ΔY (mm). t19와 같은 연습 값
r = np.hypot(xy[:, 0] - cam_x, xy[:, 1] - cam_y)  # t17과 같은 줄


def per_100mm(e: np.ndarray) -> float:
    """거리 r이 100 mm 늘 때 오차 e가 느는 양 (mm)."""
    # TODO(빈칸): np.polyfit(r, e, 1)은 직선 e = a·r + b의 [a, b]를 돌려준다. a는 1 mm당 기울기이니 100을 곱한다.
    # 예: np.polyfit(np.array([0.0, 100.0]), np.array([1.0, 3.0]), 1)[0]은 0.02다.
    return np.polyfit(r, e, 1)[0] * 100


before = np.hypot(d[:, 0], d[:, 1])
after = np.hypot(*(d - d.mean(axis=0)).T)  # t19의 보정 뒤 거리
print("카메라 아래에서 가까운 순서 | 보정 뒤 거리 (# 하나는 약 0.1 mm)")
for radius, error in sorted(zip(r, after)):
    print(f"{radius:5.1f} mm | {error:5.2f} mm {'#' * round(error * 10)}")

if max(r) == min(r):
    print("모두 같은 거리라 기울기를 구할 수 없다.")
else:
    print(f"보정 전: 100 mm당 {per_100mm(before):+.1f} mm")
    print(f"보정 뒤: 100 mm당 {per_100mm(after):+.1f} mm")
