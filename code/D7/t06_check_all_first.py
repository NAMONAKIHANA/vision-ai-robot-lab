"""D7 t06 — 한 점씩 검사하며 움직이면 검사에 실패한 경유점 앞까지는 이미 움직인 뒤다. 움직이기 전에 6개를 모두 검사하면 하나도 움직이지 않는다. 2_move_path.py check_path()의 이유다.

실행: python t06_check_all_first.py
"""

Z_MIN = 30.0
zs = [200.0, 22.3, 200.0, 200.0, 90.0, 200.0]  # 경유점 6개의 Z. 2번이 최저 허용 높이보다 낮다

# 방법 A: 한 점씩 검사하며 움직인다
moved = 0
for z in zs:
    if z < Z_MIN:
        break
    moved += 1
print("A 한 점씩 검사하며 움직이면 이동한 경유점:", moved)

# 방법 B: 움직이기 전에 6개를 모두 검사한다
sent = 0
# TODO(빈칸): 6개 모두 Z_MIN 이상 = 가장 낮은 Z도 Z_MIN 이상. min() 함수로 가장 낮은 Z를 구해 비교하는 식을 쓴다.
# 참고: min(리스트)는 가장 작은 값 하나를 돌려준다. 예: min([5, 2, 9]) → 2
if min(zs) >= Z_MIN:
    sent = len(zs)
print("B 먼저 모두 검사하면 이동한 경유점:", sent)
