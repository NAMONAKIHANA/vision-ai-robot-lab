"""D2 t01 — 바닥이 기울어 있으면 depth 기준값(문턱) 하나로는 물체만 고르지 못한다.

실행: python t01_floor_tilt.py
"""

import numpy as np

# 카메라가 비스듬히 보면 바닥 depth가 자리마다 다르다 (왼쪽 위가 가깝다)
depth = np.array([[346.0, 348.0, 350.0, 352.0],
                  [348.0, 330.0, 332.0, 354.0],  # 가운데 두 칸이 높이 20 mm 물체
                  [350.0, 352.0, 354.0, 356.0]], dtype=np.float32)
# TODO(빈칸): 기준값(문턱) THRESH(mm)를 정한다. 349를 넣어 실행하고, 값을 바꿔 다시 실행해 본다.
THRESH = ____  # mm. 이보다 가까우면 물체로 본다

near = depth < THRESH
print(near)
print("물체로 본 칸:", int(near.sum()), "(진짜 물체는 2칸)")
