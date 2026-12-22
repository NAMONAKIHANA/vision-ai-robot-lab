"""D6 t08 — 끝단이 갈 목표 자세는 Z가 물체 윗면 Z에 띄우는 높이를 더한 값이다. 3_move_above.py의 Pose 줄과 같다. 로봇은 없다.

실행: python t08_target_z.py
"""

from collections import namedtuple

Pose = namedtuple("Pose", "x_mm y_mm z_mm rotation_deg")  # robot_io.Pose와 같은 이름의 값 묶음
base = {"x_mm": 423.8, "y_mm": -34.4, "z_mm": 22.3}  # 한 점으로 구한 연습 값(지금 base_target.json은 점 전체라 423.6, -34.7, 24.1)
Z_MIN, Z_MAX = 30.0, 400.0  # mm. 연습 robot.json의 Z 작업 범위
TOOL = (180.0, 0.0, 0.0)  # 도. 연습 robot.json의 tool_rotation_deg

for CLEARANCE_MM in (100.0, -20.0, 500.0):  # 3_move_above.py 맨 위 값
    # TODO(빈칸): 목표 자세 Pose를 만든다. x, y는 base 값 그대로, Z는 물체 윗면 Z(base["z_mm"]) + CLEARANCE_MM, 마지막은 TOOL.
    # Pose(x_mm, y_mm, z_mm, rotation_deg)는 위치 인자 네 개로 만든다. 예: Pose(1.0, 2.0, 3.0, (0.0, 0.0, 0.0))은 x_mm 1.0, y_mm 2.0, z_mm 3.0인 Pose다.
    pose = Pose(base["x_mm"], base["y_mm"], base["z_mm"] + CLEARANCE_MM, TOOL)
    where = "안" if Z_MIN <= pose.z_mm <= Z_MAX else "밖"
    print(f"띄우는 높이 {CLEARANCE_MM:.0f} → 끝단 Z {pose.z_mm:.1f} mm, 작업 범위 {where} ({Z_MIN:.0f}~{Z_MAX:.0f})")
