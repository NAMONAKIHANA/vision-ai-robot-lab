"""D6 t18 — 그리퍼를 달면 로봇에 보낼 플랜지 자리는 손가락 끝 자리에서 그리퍼 길이만큼 도구 Z축을 거슬러 올라간 점이다. robot_io.to_flange와 같은 계산이다. 로봇은 없다.

D6·D7은 그리퍼가 없어 길이가 0이다. D8부터 그리퍼(JEGK)를 달고 길이를 robot.json의 tool_offset_mm에만 넣는다(펜던트 TCP는 0). 237 mm는 아직 재지 않은 예시 값이다.
실행: python t18_tool_flange.py
"""

tip = (423.6, -34.7, 124.1)  # 손가락 끝 목표 X, Y, Z (mm). 연습 물체 가장 높은 곳 Z 24.1 + CLEARANCE_MM 100
AXES = {  # 도구 Z축(플랜지 → 손가락 끝 방향)의 베이스 성분. robot_io._tool_axis가 tool_rotation_deg로 구한다
    "곧게 아래 (180, 0, 0)": (0.0, 0.0, -1.0),
    "20° 기울임 (180, 20, 0)": (-0.3420, 0.0, -0.9397),
}

for name, axis in AXES.items():
    for length_mm in (0.0, 237.0):  # 0 = 그리퍼 없음(D6·D7), 237 = JEGK 예시 길이
        # TODO(빈칸): 플랜지 = 손가락 끝 − 길이 × 도구 Z축. 세 성분(X, Y, Z)을 튜플로 만든다.
        # 예: tip이 (1, 2, 3), axis가 (0, 0, -1), 길이가 10이면 (1, 2, 13)이다. zip(tip, axis)로 성분을 짝지을 수 있다.
        flange = tuple(p - length_mm * a for p, a in zip(tip, axis))
        print(f"{name}, 그리퍼 {length_mm:.0f} mm → 플랜지 X {flange[0]:.1f}  Y {flange[1]:.1f}  Z {flange[2]:.1f} mm")
