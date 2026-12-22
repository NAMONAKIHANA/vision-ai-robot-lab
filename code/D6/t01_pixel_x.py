"""D6 t01 — 픽셀의 가로 위치 u와 depth Z로 카메라 좌표 X를 구한다. 2_to_base.py 빈칸 1 바로 위 X 줄과 같은 식이다.

실행: python t01_pixel_x.py
"""

# 연습 내부 파라미터 (0_make_sample.py와 같은 값)
fx, cx = 1811.6, 640.0  # px
z = 332.7  # depth (mm)

for u in (452.9, 640.0, 827.1):  # 사진에서 가로 위치 (px)
    # TODO(빈칸): 카메라 좌표 X(mm)를 쓴다. (u - cx)에 z를 곱하고 fx로 나눈다.
    x = (u - cx) * z / fx
    print(f"u {u:5.1f} → X {x:6.1f} mm")

# 같은 depth Z에서는 u가 cx에서 멀수록 |X|가 크다
print(f"cx = {cx:.0f}: u가 cx보다 작으면 X는 음수(사진 왼쪽), 크면 양수(오른쪽)")
