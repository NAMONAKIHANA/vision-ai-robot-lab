"""D4 t12 — 혼동 표에서 클래스마다 재현율과 정밀도를 읽는다. 3b_per_class.py의 per_class_lines()와 같은 계산.

실행: python t12_per_class.py
"""

import numpy as np

names = {1: "상자", 2: "원통", 3: "판"}
table = np.array([  # [정답, 모델]. 0번 행 = 오검출, 0번 열 = 미검출
    [0, 1, 0, 0],
    [1, 7, 1, 0],
    [0, 2, 4, 2],
    [2, 0, 0, 6],
])
for k, name in names.items():
    truth = table[k].sum()  # 정답이 k인 물체 수 (미검출 포함)
    # TODO(빈칸): 재현율 = 정답 k 물체 중 정검출(k행 k열)의 비율
    recall = table[k, k] / truth
    given = table[:, k].sum()  # 모델이 k로 낸 검출 수 (오검출 포함)
    precision = table[k, k] / given if given else None
    print(f"{k} {name}: 정답 {truth}개, 재현율 {recall:.2f}, 모델이 낸 {given}개, 정밀도 {precision:.2f}")
