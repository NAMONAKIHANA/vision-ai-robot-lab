"""D8 t03 — 멈춘 경유점에 따라 DO가 켜져 있는지 정한다.

실행: python t03_stop_state.py
"""

GRIP_AT, RELEASE_AT = 2, 5  # 1_pick_place.py와 같은 값. 경유점 번호는 1부터 6까지다
states = {}  # 경유점 번호 → 가는 중에 DO가 켜져 있는가
# 아래 반복은 1번부터 6번까지, 그 경유점으로 가는 중에 멈춘 경우를 하나씩 본다.

for n in range(1, 7):
    # TODO(빈칸): n번으로 가는 중에 DO가 켜져 있으면 True. GRIP_AT에 도착한 뒤부터 RELEASE_AT에 도착하기 전까지다.
    do_on = GRIP_AT < n <= RELEASE_AT
    states[n] = do_on
    print(f"{n}번으로 가는 중 멈춤: DO {'켜짐' if do_on else '꺼짐'}")
print("DO가 켜진 채 멈추는 경우:", [n for n, on in states.items() if on])
