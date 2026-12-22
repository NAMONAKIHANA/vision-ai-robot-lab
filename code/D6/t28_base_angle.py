"""D6 t28 — 사진 속 긴 변 방향을 T_base_cam의 회전으로 옮겨 베이스 각도를 구한다. 2_to_base.py는 같은 각도를 마스크 점 전체가 퍼진 방향으로 구하고, D7·D8이 그 값으로 그리퍼 방향을 정한다.

실행: python t28_base_angle.py
"""

import math

import numpy as np

R = np.array([[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -1.0]])  # 연습 T_base_cam의 방향 (t05 행렬의 왼쪽 위 3×3)


def fold_half_turn(deg: float) -> float:
    """길쭉한 물체는 180° 돌려도 같은 모양이라 각도를 −90 초과 90 이하로 접는다. 2_to_base.py와 같은 함수다."""
    deg = (deg + 180.0) % 360.0 - 180.0
    if deg <= -90.0:
        deg += 180.0
    elif deg > 90.0:
        deg -= 180.0
    return deg


for image_deg in (0.0, 30.0, 60.0, -9.5):  # 사진 속 긴 변 각도 (°). u축에서 v쪽으로 잰다. -9.5는 연습 target.json 값
    d_cam = np.array([math.cos(math.radians(image_deg)), math.sin(math.radians(image_deg)), 0.0])  # 카메라 좌표에서 긴 변이 놓인 방향
    # TODO(빈칸): 방향은 위치가 아니라서 이동 성분을 더하지 않는다. 방향 R과 d_cam을 @로 곱한다.
    d_base = R @ d_cam
    raw = math.degrees(math.atan2(d_base[1], d_base[0]))  # 베이스 X축에서 잰 각도 (°)
    print(f"사진 {image_deg:+5.1f}° → 베이스에서 본 방향 ({d_base[0]:+.2f}, {d_base[1]:+.2f}) → {raw:+7.1f}° → 접으면 {fold_half_turn(raw):+5.1f}°")
