"""D8 t02 — 경유점 도착 시각을 거리 ÷ 속도, 속도를 올리고 줄이는 시간, 기다린 시간으로 이어 붙인다.

실행: python t02_do_timeline.py
"""

GRIP_WAIT_S = 0.5
ACCEL_MM_S2 = 200.0  # 가속도 (D6 robot_io.py의 ACCEL_MM_S2와 같은 값). 멈춘 데서 속도 v까지 올리고 v에서 멈추는 데 구간마다 v ÷ 가속도가 더 든다
legs = [(125.9, 20), (125.9, 20), (236.5, 20), (110.0, 20), (110.0, 20)]  # 1→2, 2→3 … 5→6 (거리 mm, 속도 mm/s)

arrive = [0.0]  # 1번 도착을 0 s로 둔다
for n, (mm, v) in enumerate(legs, 2):
    wait = GRIP_WAIT_S if n in (3, 6) else 0.0  # 2번, 5번에서 DO를 바꾼 뒤 기다린다
    # TODO(빈칸): n번 도착 시각 = 앞 경유점 도착 시각 + 기다린 시간 + 거리 ÷ 속도 + 속도를 올리고 줄이는 시간(속도 ÷ 가속도)
    arrive.append(arrive[-1] + wait + mm / v + v / ACCEL_MM_S2)
print("도착 시각 (s):")
print([round(a, 2) for a in arrive])
print(f"DO 켬 {arrive[1]:.2f} s, 끔 {arrive[4]:.2f} s")
print(f"켜진 시간 {arrive[4] - arrive[1]:.2f} s")
table_s = sum(mm / v for mm, v in legs[1:4]) + GRIP_WAIT_S  # 경로 표처럼 거리 ÷ 속도만 더한 값
print(f"경로 표 방식(거리 ÷ 속도 + 기다림) {table_s:.2f} s → 차이 {arrive[4] - arrive[1] - table_s:+.2f} s")
