"""D6 t15 — 카메라 방향(R)이 조금 틀리면 물체까지 거리(Z)만큼의 지렛대로 베이스 좌표가 틀어진다. 4_fault_inject.py의 R 고장 줄을 미리 계산한다.

실행: python t15_tilt_lever.py
"""

import math

for deg in (0.5, 1.0, 2.0):
    for name, z in (("물체 윗면", 332.7), ("바닥", 358.0)):  # 카메라에서 물체 윗면까지 거리 (mm)
        # TODO(빈칸): 거리 z에서 각도 deg만큼 틀어진 점의 옆 이동량. z · tan(각도). math.tan은 라디안을 받으므로 math.radians(deg)를 넣는다.
        # math.radians(도)는 도를 라디안으로 바꾸고, math.tan(라디안)은 탄젠트를 돌려준다. 예: math.tan(math.radians(45))는 1.0이다.
        shift = z * math.tan(math.radians(deg))
        print(f"R이 {deg}° 틀리면 {name} Z {z:.1f} mm에서 {shift:.1f} mm")
