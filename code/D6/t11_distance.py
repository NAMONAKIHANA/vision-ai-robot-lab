"""D6 t11 — ΔX, ΔY로 끝단과 물체 중심 사이 거리를 구한다. 6_error_map.py의 5회 표 거리 칸과 같은 식이다.

실행: python t11_distance.py
"""

import numpy as np

dx = np.array([3.0, -2.0, 5.0, 1.0, -1.0])  # 연습 값 (mm). 자로 잰 값이 아니다
dy = np.array([4.0, 2.0, -3.0, 2.0, 1.0])

# TODO(빈칸): 거리 √(ΔX² + ΔY²)를 쓴다. np.sqrt와 ** 2를 쓴다.
# np.sqrt(a)는 원소별 제곱근, a ** 2는 원소별 제곱이다. 예: np.sqrt(p ** 2 + q ** 2)는 배열 p, q에서 같은 위치끼리 √(p² + q²)를 구한 배열이다.
dist = ____
for n in range(len(dist)):
    print(f"{n + 1}회: ΔX {dx[n]:+.1f}  ΔY {dy[n]:+.1f} → 거리 {dist[n]:.1f} mm")
print(f"가장 큰 거리: {dist.max():.1f} mm")
