"""D5 t03 — 마스크 안이면서 depth가 있는 칸만 고른다. 2_pick_target.py 빈칸 1과 같다.

실행: python t03_inside.py
"""

import numpy as np

region = np.zeros((4, 6), np.uint8)
region[1:4, 1:5] = 1  # 모델 마스크 윤곽 안쪽 (12칸)
depth = np.full((4, 6), 560.0, np.float32)
depth[0, 0] = np.nan  # 마스크 밖의 빈 픽셀
depth[1, 2] = np.nan  # 마스크 안의 빈 픽셀
depth[2, 3] = 0.0  # 마스크 안의 빈 픽셀 (0)

valid = np.isfinite(depth) & (depth > 0)  # 빈 픽셀(NaN, 0)은 False
print("depth가 있는 칸:", int(valid.sum()), "/ 24")
# TODO(빈칸): 마스크 안이면서 depth가 있는 칸만 True인 식을 쓴다. region과 valid를 둘 다 쓴다.
# 사용법: `&`는 bool 배열 두 개를 칸마다 AND 한다. 예: (a > 3) & (b < 5). region은 0/1 숫자 배열이므로 먼저 `region > 0`처럼 bool로 바꾼다.
inside = ____
print("마스크 안에 depth가 있는 칸:", int(inside.sum()), "/ 12")
