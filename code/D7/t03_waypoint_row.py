"""D7 t03 — 경유점 한 줄은 (이름, 위치, 속도)다. 4번 「놓을 곳 위」는 1번 줄과 같은 모양이고 위치만 놓을 곳이다. 2_move_path.py 빈칸과 같은 줄이다.

실행: python t03_waypoint_row.py
"""

SAFE_Z_MM = 200.0
TRAVEL_MM_S = 20.0
target = {"x_mm": 423.8, "y_mm": -34.4, "z_mm": 22.3}
place = {"x_mm": 400.0, "y_mm": 200.0, "z_mm": 40.0}


def at(spot, z_mm):
    return (spot["x_mm"], spot["y_mm"], z_mm)  # 실제 파일은 robot_io.Pose


row1 = ("물체 위", at(target, SAFE_Z_MM), TRAVEL_MM_S)
# TODO(빈칸): 4번 "놓을 곳 위". 1번 줄처럼 (이름, at(어디, 몇 높이), 속도)로 쓴다.
row4 = ("놓을 곳 위", at(place, SAFE_Z_MM), TRAVEL_MM_S)
for n, (name, pos, speed) in ((1, row1), (4, row4)):
    print(n, name, pos, speed)
