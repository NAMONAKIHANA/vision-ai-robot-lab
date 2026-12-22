"""D6 t04 — 물체를 옮기기 전후의 베이스 좌표 차이로 축 방향을 검산한다. 실습 2의 +X, +Y 50 mm 검산과 같다.

실행: python t04_move_delta.py
"""

import numpy as np

before = np.array([423.8, -34.4])  # 옮기기 전 베이스 X, Y (mm)
cases = {  # 물체를 +X로 50 mm 옮긴 뒤의 값
    "방향이 맞음": [473.7, -34.2],
    "X 방향이 반대": [373.9, -34.3],
    "X와 Y가 바뀜": [424.0, 15.6],
}
for name, after in cases.items():
    # TODO(빈칸): 옮긴 뒤 값에서 옮기기 전 값을 뺀다. after는 리스트이고 before는 배열이니 np.array()로 배열로 바꿔서 뺀다.
    # np.array(리스트)는 리스트를 배열로 바꾼다. 배열끼리 빼면 원소별로 뺀다. 예: np.array([5, 7]) - np.array([1, 2])는 array([4, 5]).
    delta = np.array(after) - before
    print(f"{name}: ΔX {delta[0]:+.1f}  ΔY {delta[1]:+.1f}")
