"""D2 t14 — 두 마스크가 겹치는 비율(IoU)을 구한다. IoU = 둘 다 물체인 칸 수 ÷ 둘 중 하나라도 물체인 칸 수.

실행: python t14_iou.py
"""

import numpy as np

a = np.zeros((6, 8), bool)
a[1:5, 1:5] = True  # 4×4 = 16칸짜리 마스크
b = np.zeros((6, 8), bool)
b[1:5, 3:7] = True  # 같은 크기를 오른쪽으로 2칸 옮긴 마스크

both = (a & b).sum()  # 둘 다 물체인 칸 수
# TODO(빈칸): 둘 중 하나라도 물체인 칸 수. 위 줄의 &(그리고)를 |(또는)로 바꾼 것이다.
either = (a | b).sum()
print("둘 다:", both, "칸, 하나라도:", either, "칸")
print("IoU:", round(both / either, 2))
print("같은 마스크끼리:", round((a & a).sum() / (a | a).sum(), 2))
