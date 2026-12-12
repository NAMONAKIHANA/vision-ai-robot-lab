"""D5 t08 — Z가 다른 회와 크게 다른 회를 찾는다. 기록표의 Z 이상값 판정과 같다.

실행: python t08_z_outlier.py
"""

import numpy as np

# 10회 시험에서 목표 물체의 Z (mm). 연습용 숫자다
z = np.array([328.0, 327.9, 349.7, 350.2, 327.8, 328.1, 355.3, 327.9, 349.1, 328.3])
LIMIT = 20.0  # 중앙값에서 이만큼(mm)보다 멀면 이상값

median = np.median(z)
print(f"Z 중앙값: {median:.1f} mm")
# TODO(빈칸): 중앙값에서 LIMIT보다 더 먼 회의 번호(1부터)를 모은다. [k + 1 for k, x in enumerate(z) if …] 모양이다.
outliers = ____
print("이상값인 회(1부터):", outliers)
