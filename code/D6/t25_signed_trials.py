"""D6 t25 — 거리만 보면 같은 세 조를 ΔX 부호로 구분한다. 연습값은 모두 ΔY가 0이다.

실행: python t25_signed_trials.py
"""

cases = {
    "A": [3, 3, 3, 3],
    "B": [3, -3, 3, -3],
    "C": [3, 3, 3, -3],
}
for name, dx in cases.items():
    distance = sum(abs(x) for x in dx) / len(dx)
    # TODO(빈칸): 거리와 달리 ΔX의 평균은 부호를 유지한다. sum과 len을 쓴다.
    bias = sum(dx) / len(dx)
    remaining = [abs(x - bias) for x in dx]
    print(f"{name}  평균 거리 {distance:.1f} mm  평균 ΔX {bias:+.1f} mm  보정 뒤 최대 {max(remaining):.1f} mm")
