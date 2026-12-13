"""D5 t05 — 빈 픽셀 칸을 빼고 중앙값을 구한다. 빈 픽셀이 섞이면 중앙값이 nan이 된다.

실행: python t05_median_nan.py
"""

import numpy as np

# 마스크 안 depth 7칸 (mm). nan과 0은 카메라가 depth를 못 잰 칸이다.
values = np.array([324.9, 325.4, np.nan, 325.2, 0.0, 325.8, 325.5])
valid = np.isfinite(values) & (values > 0)  # depth가 있는 칸

print("빈 픽셀을 안 빼면:", np.median(values))
print("nan을 0으로 바꿔 평균:", round(float(np.mean(np.nan_to_num(values))), 1))
# TODO(빈칸): values 중 valid인 칸만 골라(values[valid]) 중앙값을 구한다.
# 사용법: np.median(배열)은 배열의 중앙값 하나를 돌려준다. 배열[bool배열]은 True인 칸만 모은 새 배열이다. 예: np.median(a[a > 0])
z = ____
print("빈 픽셀을 뺀 중앙값:", z, "mm")
