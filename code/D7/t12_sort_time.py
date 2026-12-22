"""D7 t12 — 물체 한 개를 옮기는 시간 = 촬영 + 1번 구간 + 2~6번 예상 합계 + 홈 포즈 복귀. 클래스마다 놓을 곳이 멀면 같은 일도 오래 걸린다. D9에서 몇 개를 몇 분에 옮길지 정할 때 쓴다.

실행: python t12_sort_time.py
"""

CAPTURE_S = 6.6  # 홈 포즈에서 컬러+depth 한 장 찍는 시간(s). 실제 장비 실측. 물체마다 D5가 새로 찍는다
FIRST_S = 7.1  # 1번 구간(홈 → 물체 위). 실제 장비 실측 참고값(s)
HOME_S = 14.0  # 6번 뒤 올라가서 관절 이동으로 홈에 돌아오는 시간(s). 작업 범위 Z 위쪽 끝(실제 장비 220 mm)까지 1 s + 관절 최대 61° 이동 12.7 s(실측). 물체마다 한 번 돈다
expected = {"상자": 35.4, "원통": 31.9}  # 2~6번 예상 합계(s). 2_move_path.py 출력 (연습 값)
counts = {"상자": 3, "원통": 2}  # 이번 시연에서 옮길 개수

total = 0.0
for name, seconds in expected.items():
    # TODO(빈칸): 물체 한 개 시간(s) = CAPTURE_S + FIRST_S + 예상 합계(seconds) + HOME_S
    one = CAPTURE_S + FIRST_S + seconds + HOME_S
    total += one * counts[name]
    print(f"{name}: 1개 {one:.1f} s × {counts[name]}개 = {one * counts[name]:.1f} s")
print(f"합계 {total:.1f} s = {total / 60:.1f} 분 (가감속으로 실제는 이보다 길다. 실제 장비 실측은 2~6번 예상 21.3 s가 실제 22.2 s였다)")
