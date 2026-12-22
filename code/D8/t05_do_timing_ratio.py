"""D8 t05 — 잰 DO 켜진 시간을 예상 시간으로 나눈 비율의 평균을 구한다. 이 비율로 한 회 시간을 어림한다.

실행: python t05_do_timing_ratio.py
"""

expected = [27.1, 26.1, 26.3]  # 경로 표에서 읽은 DO 켜져 있을 예상 (s)
measured = [27.6, 26.5, 26.7]  # I/O 화면과 스톱워치로 잰 시간 (s). 예시 값
ratios = [m / e for m, e in zip(measured, expected)]
print("회별 비율:", [round(r, 3) for r in ratios])
# TODO(빈칸): 평균 비율. 비율 목록의 합 ÷ 개수
mean_ratio = sum(ratios) / len(ratios)
print(f"평균 비율 {mean_ratio:.3f}")
route_s = 35.4  # 경로 표의 예상 합계 2~6번 (s)
print(f"경로 {route_s} s를 이 비율로 늘리면 {route_s * mean_ratio:.1f} s")
