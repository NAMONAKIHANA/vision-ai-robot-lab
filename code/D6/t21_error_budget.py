"""D6 t21 — 검출과 카메라 방향 오차를 하나씩 줄여 한 축의 오차가 얼마나 달라지는지 비교한다.

실행: python t21_error_budget.py
"""

import math

px, deg = 5, 0.5  # 검출 오차(px), 카메라 방향 오차(°). 한 번에 하나만 바꾼다.
parts = {  # 같은 축의 오차 크기 (mm). 실측값이 아니라 계산용 가정이다.
    "검출 (t14)": px * 332.7 / 1811.6,
    "카메라 방향 (t15)": 332.7 * math.tan(math.radians(deg)),
    "자 눈 읽기": 1.0,
}
for name, mm in parts.items():
    print(f"{name}: {mm:.2f} mm")

worst = sum(parts.values())  # 모두 같은 쪽으로 어긋날 때
# TODO(빈칸): 세 값이 서로 독립인 오차의 표준편차라면 합의 표준편차는 √(각 값의 제곱 합)이다. math.sqrt와 sum을 쓴다.
# 예: math.sqrt(sum(v ** 2 for v in [3.0, 4.0]))은 5.0이다.
rss = math.sqrt(sum(v ** 2 for v in parts.values()))
print(f"같은 쪽으로 더한 값: {worst:.2f} mm")
print(f"독립일 때 합의 표준편차: {rss:.2f} mm")
