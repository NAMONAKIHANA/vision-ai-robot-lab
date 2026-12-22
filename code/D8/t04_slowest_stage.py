"""D8 t04 — 실제 장비 줄에서 단계별 시간을 모두 더해 가장 오래 걸린 단계를 찾는다.

실행: python t04_slowest_stage.py
"""

STAGES = ("촬영", "검출", "좌표변환", "모션+DO")
rows = [  # 모드, 단계별 시간 4칸 (s). 예시 값: 실제 장비 줄은 촬영 6.6 s 안팎, 모션+DO는 첫 구간·홈 복귀·Enter 기다림을 포함해 80 s대로 어림했다
    ("연습", 0.4, 7.1, 0.2, 1.1),
    ("실제 장비", 6.8, 7.4, 0.2, 87.1),
    ("실제 장비", 6.7, 6.9, 0.3, 85.6),
]
real_rows = [r for r in rows if r[0] == "실제 장비"]  # 실제 장비 줄만 고른다

# TODO(빈칸): 실제 장비 줄의 단계별 시간 합이 가장 큰 단계가 몇 번째(0부터)인지 쓴다. 시간 칸은 r[1]~r[4]다. max(range(4), key=함수)는 key 값이 가장 큰 i를 돌려준다. 아래 totals는 아직 없으니 key에서 real_rows를 직접 더한다(lambda i: …).
# 사용법: max(후보들, key=함수)는 후보마다 함수를 불러, 그 값이 가장 큰 후보를 돌려준다. 예: max(range(3), key=lambda i: [5, 9, 2][i])는 1이다(i=1일 때 9가 가장 크다).
slowest = max(range(4), key=lambda i: sum(r[1 + i] for r in real_rows))
totals = [sum(r[1 + i] for r in real_rows) for i in range(4)]
print(f"가장 느린 단계: {STAGES[slowest]}")
for name, t in zip(STAGES, totals):
    print(f"  {name} 평균 {t / len(real_rows):.1f} s {t / sum(totals):.0%}")
