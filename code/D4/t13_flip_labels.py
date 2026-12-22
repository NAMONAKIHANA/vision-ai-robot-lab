"""D4 t13 — 클래스 번호를 일부러 다음 번호로 바꾼다. 4_experiment.py mislabel=…의 mislabel()과 같은 계산.

실행: python t13_flip_labels.py
"""

import numpy as np

K = 3  # 클래스 수 (번호 1, 2, 3)
labels = np.array([1, 2, 3, 1, 2, 3, 1, 2, 3, 1])  # 물체 10개의 정답 클래스
flip = {0, 4, 9}  # 이 번호의 물체만 바꾼다 (실험에서는 무작위로 고른다)
new = labels.copy()
for i in range(len(new)):
    if i in flip:
        # TODO(빈칸): 다음 번호로 바꾼다. 1→2, 2→3, 3→1. 나머지(%)와 +1을 쓴다.
        new[i] = new[i] % K + 1
print("원래:", labels.tolist())
print("바뀐 뒤:", new.tolist())
print(f"바뀐 물체 {int((new != labels).sum())}개 / {len(labels)}개 = {(new != labels).mean():.0%}")
