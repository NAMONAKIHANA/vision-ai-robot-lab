"""D6 t07 — 이동 성분의 단위가 m로 보이면 멈춘다. 2_to_base.py load_extrinsic의 단위 검사 줄과 같다.

실행: python t07_unit_mm.py
"""

import numpy as np

cases = {
    "mm로 적음": [450.0, 0.0, 355.0],
    "m로 적음": [0.45, 0.0, 0.355],
    "전부 0": [0.0, 0.0, 0.0],
}
for name, t in cases.items():
    t = np.array(t)
    # TODO(빈칸): 이동 성분 절댓값 중 가장 큰 값이 10보다 작으면 True.
    # np.abs(a)는 원소별 절댓값 배열, 배열.max()는 가장 큰 원소다. 예: np.abs(a).max() < 3은 a의 절댓값 중 가장 큰 값이 3보다 작은지 묻는다.
    stop = np.abs(t).max() < 10
    print(f"{name}: {'멈춤' if stop else '통과'}")
