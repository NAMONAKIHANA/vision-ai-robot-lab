"""D6 t02 — T_base_cam에서 카메라가 베이스 좌표의 어디에 있고 어느 쪽을 보는지 읽는다. 실습 2에서 줄자로 잰 값과 맞춰 본다.

실행: python t02_cam_position.py
"""

import numpy as np

T_base_cam = np.array([[0.0, -1.0, 0.0, 450.0],
                       [-1.0, 0.0, 0.0, 0.0],
                       [0.0, 0.0, -1.0, 355.0],
                       [0.0, 0.0, 0.0, 1.0]])  # 연습 값 (mm). 카메라 좌표 → 베이스 좌표
TABLE_Z_MM = -7.7  # 작업대의 베이스 Z (mm). 연습 값
origin = np.array([0.0, 0.0, 0.0, 1.0])  # 카메라 좌표의 원점(렌즈 자리). 끝에 1을 붙였다
ahead = np.array([0.0, 0.0, 100.0, 1.0])  # 렌즈에서 보는 쪽으로 100 mm 앞의 점

# TODO(빈칸): 카메라 좌표의 원점을 베이스 좌표로 바꾼다. T_base_cam에 origin을 @로 곱한다.
cam_pos = T_base_cam @ origin
look = (T_base_cam @ ahead - cam_pos)[:3] / 100.0  # 보는 방향 (베이스 좌표, 길이 1)
tilt = np.degrees(np.arccos(-look[2]))  # 바로 아래(−Z)에서 기울어진 각도
print("카메라 위치 (베이스 X, Y, Z):", np.round(cam_pos[:3], 1), " T_base_cam의 넷째 열:", T_base_cam[:3, 3])
print(f"작업대에서 카메라까지 높이: {cam_pos[2] - TABLE_Z_MM:.1f} mm")
print(f"보는 방향: {np.round(look, 3)}  수직에서 {tilt:.1f}° 기울어짐")
