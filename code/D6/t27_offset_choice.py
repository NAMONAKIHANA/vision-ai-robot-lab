"""D6 t27 — 같은 다섯 자리에서 평균 거리와 최대 거리를 줄이는 보정 후보를 각각 고른다.

실행: python t27_offset_choice.py
"""

dx = [4, 4, 4, 4, -1]  # t26과 같은 연습값 (mm). ΔY는 모두 0이다.
for offset in (0.0, -3.0, -1.5, -4.0):
    # TODO(빈칸): 각 ΔX에 같은 보정값을 더하고 거리를 구한다. abs로 부호를 없앤다.
    distances = [abs(x + offset) for x in dx]
    avg = sum(distances) / len(distances)
    print(f"보정값 {offset:+.1f} mm  평균 거리 {avg:.1f} mm  최대 거리 {max(distances):.1f} mm")
