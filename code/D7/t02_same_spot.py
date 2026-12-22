"""D7 t02 — 물체와 놓을 곳의 수평 거리(X, Y만)가 SAME_SPOT_MM보다 가까우면 같은 자리로 보고 멈춘다. 2_move_path.py check_spots()의 검사다.

실행: python t02_same_spot.py
"""

SAME_SPOT_MM = 50.0
object_xy = (423.8, -34.4)  # 물체 X, Y (mm)
places = {"연습 놓을 곳": (400.0, 200.0), "물체를 그대로 둔 자리": (410.0, -25.0), "옆 자리": (478.0, -34.4)}

for name, xy in places.items():
    # TODO(빈칸): 물체와 놓을 곳 사이 수평 거리(mm) = (X 차이² + Y 차이²)의 제곱근(** 0.5). Z는 넣지 않는다.
    # 참고: math.hypot(dx, dy)는 sqrt(dx**2 + dy**2)와 같다. 예: math.hypot(3, 4) → 5.0. 이 파일은 math를 import하지 않았으니 ** 0.5로 써도 된다
    gap = ((object_xy[0] - xy[0]) ** 2 + (object_xy[1] - xy[1]) ** 2) ** 0.5
    print(f"{name}: {gap:.1f} mm →", "같은 자리, 멈춘다" if gap < SAME_SPOT_MM else "통과")
