"""D6 t05 — 카메라 좌표 끝에 1을 붙여 4×4 행렬에 곱한다. 2_to_base.py 빈칸 2와 같은 줄이다.

실행: python t05_matmul.py
"""

import numpy as np

T = np.array([[0.0, -1.0, 0.0, 450.0],
              [-1.0, 0.0, 0.0, 0.0],
              [0.0, 0.0, -1.0, 355.0],
              [0.0, 0.0, 0.0, 1.0]])  # 연습 T_base_cam (mm)
p_cam = np.array([34.4, 26.2, 332.7])
p = np.append(p_cam, 1.0)  # (X, Y, Z, 1)
q = np.append(p_cam, 0.0)  # 끝에 0을 붙이면?

# TODO(빈칸): 4×4 행렬 T와 p를 곱한 결과(@)에서 앞 3개만 남긴다.
p_base = ____
print("1을 붙임:", np.round(p_base, 1))
print("0을 붙임:", np.round((T @ q)[:3], 1))
