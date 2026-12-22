"""D6 t10 — 가상 시계로 도착을 기다리다 제한 시간을 넘으면 대기를 끝낸다. 로봇은 연결하지 않는다.
실습실 로봇은 이동 중에 정지 명령을 받지 못한다(robot_io.py 머리말). 이동 중 정지는 펜던트 비상정지로 한다.

실행: python t10_timeout.py
"""

TIMEOUT_S = 15.0
POLL_S = 0.05  # 확인 간격 (s)


def wait_arrival(arrive_after_s: float) -> str:
    now = 0.0  # 가짜 시계. 실제로는 time.monotonic()
    deadline = now + TIMEOUT_S
    while now < arrive_after_s:  # 아직 도착하지 않음
        # TODO(빈칸): 지금 시각이 deadline을 넘었으면 True.
        if now > deadline:
            return f"제한 시간 초과 ({now:.1f} s): 도착 대기 종료"
        now += POLL_S
    return f"도착 ({now:.1f} s)"


print("5 s 걸리는 이동:", wait_arrival(5.0))
print("20 s 걸리는 이동:", wait_arrival(20.0))
