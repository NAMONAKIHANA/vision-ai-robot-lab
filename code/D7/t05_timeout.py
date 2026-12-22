"""D7 t05 — 예상 시간이 제한 시간(timeout_s)보다 길면 그 구간은 움직이기 전에 거부된다. 2_move_path.py check_path()의 마지막 검사다.

실행: python t05_timeout.py
"""


TIMEOUT_S = 60.0
distance_mm = 127.7  # 2번 구간: 200.0 - 72.3
print(f"2번 구간 {distance_mm} mm, 제한 시간 {TIMEOUT_S:.0f} s")

# 속도(mm/s)마다 예상 시간을 구해 제한 시간과 비교한다
for speed in (20.0, 5.0, 2.0):
    seconds = distance_mm / speed
    # TODO(빈칸): 예상 시간(seconds)이 제한 시간보다 길면 True인 식을 쓴다.
    too_long = seconds > TIMEOUT_S
    print(f"{speed:.0f} mm/s: 예상 {seconds:.1f} s →", "거부" if too_long else "통과")
