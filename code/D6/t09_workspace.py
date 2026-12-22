"""D6 t09 — 목표가 작업 범위 안인지 묻는다. nan은 어떤 비교도 거짓이라 밖으로 본다. robot_io.py check_pose의 줄과 같다.

실행: python t09_workspace.py
"""

low, high = 30.0, 400.0  # mm. 연습 robot.json의 Z 작업 범위
values = {
    "범위 안": 122.3,
    "위로 벗어남": 522.3,
    "아래로 벗어남": 22.3,
    "숫자가 아님": float("nan"),
}
for name, value in values.items():
    # TODO(빈칸): 범위 안이면 True. low <= value <= high 모양으로 쓴다.
    inside = low <= value <= high
    print(f"{name} ({value:.1f}): {'통과' if inside else '거부'}")
