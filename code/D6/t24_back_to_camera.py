"""D6 t24 — 베이스 좌표에서 카메라 좌표를 복원해 원래 점과 비교한다.

실행: python t24_back_to_camera.py
"""

import numpy as np

# t05의 연습 행렬에서 방향 R과 카메라 위치 t를 나눈 값이다.
R = np.array([[0, -1, 0], [-1, 0, 0], [0, 0, -1]])
t = np.array([450.0, 0.0, 355.0])  # mm
camera = np.array([34.4, 26.2, 332.7])
base = R @ camera + t

# TODO(빈칸): 먼저 베이스 좌표에서 카메라 위치를 뺀다. 그 차이에 R의 전치 R.T를 왼쪽에서 곱한다.
# @는 행렬 곱이다. 거꾸로 돌릴 때는 괄호로 계산 순서를 정한다.
back = R.T @ (base - t)
print("베이스 (mm):", np.round(base, 1))
print("복원한 카메라 좌표 (mm):", np.round(back, 1))
print("축별 차이 (mm):", np.round(back - camera, 2))
