"""D7 t04 — 구간 예상 시간 = 앞 경유점에서 온 거리 ÷ 속도. 2_move_path.py segment_seconds()의 핵심 줄이다.

실행: python t04_segment_seconds.py
"""

import itertools
import math

path = [  # (이름, (X, Y, Z) mm, 속도 mm/s)
    ("물체 위", (423.8, -34.4, 200.0), 20.0),
    ("집는 높이", (423.8, -34.4, 72.3), 20.0),
    ("다시 물체 위", (423.8, -34.4, 200.0), 20.0),
    ("놓을 곳 위", (400.0, 200.0, 200.0), 20.0),
]

for (_, before, _), (name, pos, speed) in itertools.pairwise(path):
    distance = math.dist(before, pos)  # 앞 경유점에서 이 경유점까지 거리 (mm)
    # TODO(빈칸): 예상 시간(s) = 거리 ÷ 속도
    seconds = distance / speed
    print(f"{name}: 거리 {distance:.1f} mm, 예상 {seconds:.1f} s")
