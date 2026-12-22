"""D6 t26 — 다섯 자리 중 하나를 빼고 보정값을 구한 뒤, 빼 둔 자리에서 시험한다.

실행: python t26_holdout.py
"""

dx = [4, 4, 4, 4, -1]  # 연습 ΔX (mm). ΔY는 모두 0이다.
mean = sum(dx) / len(dx)
print(f"같은 다섯 자리로 계산한 최대 거리: {max(abs(x - mean) for x in dx):.2f} mm")
for i, x in enumerate(dx):
    train = dx[:i] + dx[i + 1:]  # i번째만 제외한다. 같은 값이 또 있어도 남긴다.
    # TODO(빈칸): 보정값은 train에 남은 값의 평균과 부호가 반대다. 시험할 x는 쓰지 않는다.
    offset = -sum(train) / len(train)
    print(f"{i + 1}번 제외  보정값 {offset:+.2f} mm  제외한 자리의 거리 {abs(x + offset):.2f} mm")
