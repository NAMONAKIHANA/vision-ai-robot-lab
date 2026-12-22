"""D6 t19 — 평균 보정을 더한 뒤 5회에 남는 어긋남을 구하고, 보정을 한 번 더 하면 줄어드는지 본다.

실행: python t19_offset_residual.py
"""

import numpy as np

d = np.array([[3.2, 2.3], [3.0, 0.0], [5.0, 1.2], [5.8, -1.5], [5.6, 1.2]])  # 5회 ΔX, ΔY (mm). 5_make_offset.py sample과 같은 연습 값
mean = d.mean(axis=0)

# TODO(빈칸): 목표에 평균의 반대(−평균)를 더하면 회마다 남는 어긋남은 「그 회 값 − 평균」이다. d와 mean을 쓴다.
# 5×2 배열에서 길이 2 배열을 빼면 행마다 뺀다. 예: np.array([[1.0, 2.0], [3.0, 4.0]]) - np.array([1.0, 1.0])은 [[0, 1], [2, 3]]이다.
res = d - mean
for n, (a, b) in enumerate(res):
    print(f"{n}번: 보정 뒤 ΔX {a:+.2f}  ΔY {b:+.2f}  거리 {np.hypot(a, b):.2f} mm")
print(f"평균 거리: 보정 전 {np.hypot(*d.T).mean():.2f} mm → 보정 뒤 {np.hypot(*res.T).mean():.2f} mm")
again = np.round(-res.mean(axis=0), 2) + 0.0  # + 0.0은 -0.00 표시를 0.00으로 바꾼다
print(f"같은 5회로 구한 두 번째 보정값: X {again[0]:+.2f}  Y {again[1]:+.2f} mm")
