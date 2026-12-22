"""D7 t08 — 물체 자리를 바꾼 뒤 D5, D6을 다시 실행하지 않으면 2_move_path.py는 옛 base_target.json 자리로 간다. 앞 회와 자리가 같으면 다시 실행하지 않았다는 신호다.

실행: python t08_moved.py
"""

import itertools
import math

MOVED_MM = 10.0
runs = [(423.8, -34.4), (457.5, -39.1), (457.5, -39.1), (512.0, 59.0), (484.0, 74.4)]  # 회별 base_target.json X, Y (mm). 연습용 예시 값

gaps = [math.dist(before, now) for before, now in itertools.pairwise(runs)]  # 앞 회와의 거리 (mm). 2회부터
for n, gap in enumerate(gaps, 2):
    print(f"{n}회: 앞 회에서 {gap:.1f} mm")
# TODO(빈칸): 앞 회와의 거리가 MOVED_MM보다 가까운 회의 번호만 모은 리스트를 만든다. gaps의 첫 값이 2회다.
# 참고: enumerate(값들, 시작번호)는 (번호, 값) 쌍을 차례로 낸다. 리스트 컴프리헨션에 if를 붙이면 조건을 만족하는 것만 모은다. 예: [n for n, v in enumerate([5, 1, 7], 1) if v > 4] → [1, 3]
same = [n for n, gap in enumerate(gaps, 2) if gap < MOVED_MM]
print("자리 그대로인 회:", same)
