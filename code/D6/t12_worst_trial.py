"""D6 t12 — 5회 거리 중 가장 큰 회를 찾는다. 6_error_map.py의 5회 표에서 한 회만 크게 벗어난 경우를 가려낸다.

실행: python t12_worst_trial.py
"""

import numpy as np

dist = np.array([4.1, 2.8, 12.6, 2.2, 3.9])  # 연습 값 (mm). 자로 잰 값이 아니다

for n, d in enumerate(dist, start=1):  # 회 번호는 1부터
    print(f"{n}회: {d:.1f} mm")

# TODO(빈칸): 가장 큰 거리가 몇 번째 회인지 쓴다. np.argmax는 0부터 세므로 1을 더한다. 결과는 int()로 감싸 정수로 만든다.
# np.argmax(a)는 배열 a에서 가장 큰 값의 위치(0부터 센 정수)를 돌려준다. 예: np.argmax(np.array([1, 9, 3]))은 1이다.
worst = int(np.argmax(dist)) + 1
print(f"가장 큰 회: {worst}번, 거리 {dist[worst - 1]:.1f} mm")
print(f"나머지 4회 중 최대: {np.delete(dist, worst - 1).max():.1f} mm")
