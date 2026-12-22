"""D6 t11 — 마스크 안 점 전체의 베이스 Z에서 물체의 가장 높은 곳을 고른다. 한 점이나 최댓값이 아니라 95% 자리의 값을 쓴다. 2_to_base.py summarize의 줄과 같다.

실행: python t11_top_points.py
"""

import numpy as np

TOP_PCT = 95  # 2_to_base.py 맨 위 값과 같다
flat = np.linspace(23.6, 24.2, 41)  # 평평한 윗면의 베이스 Z 41점 (mm). 연습 값이다
cases = {
    "평평한 윗면": flat,
    "튀는 점 1개 (61 mm)": np.append(flat[:-1], 61.0),
    "가운데가 뚫린 물체 (가운데 점은 작업대)": np.where(np.arange(41) == 20, -7.7, flat),
    "기울어 놓인 윗면 (20~28 mm)": np.linspace(20.0, 28.0, 41),
}
for name, z in cases.items():
    # TODO(빈칸): z를 작은 순서로 세웠을 때 TOP_PCT% 자리의 값을 구한다. np.percentile을 쓴다.
    # np.percentile(a, q)는 배열 a의 q% 자리 값이다. 예: np.percentile(np.array([1.0, 2.0, 3.0, 4.0, 5.0]), 50)은 3.0이다.
    top = np.percentile(z, TOP_PCT)
    print(f"{name}: 가운데 한 점 {z[20]:5.1f}  중앙값 {np.median(z):5.1f}  최댓값 {z.max():5.1f}  {TOP_PCT}% {top:5.1f} mm")
