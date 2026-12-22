"""D4 t14 — 문턱을 올려 가며 오검출이 처음 0이 되는 문턱을 고른다. 5_score_curve.py의 lowest_clean()과 같은 판단.

실행: python t14_score_pick.py
"""

# SCORE_MIN별 오검출 수 (0.05 간격, 문턱이 오르면 오검출은 늘지 않는다)
false_counts = {0.3: 5, 0.35: 3, 0.4: 2, 0.45: 1, 0.5: 1, 0.55: 0, 0.6: 0, 0.9: 0}
# TODO(빈칸): 오검출이 0인 문턱만 모아 그중 가장 낮은 것. 조건이 있는 min()과 제너레이터를 쓴다.
# 사용법: min(식 for 이름 in 모음 if 조건)은 조건을 만족하는 값 중 가장 작은 것이다. 딕셔너리.items()는 (키, 값) 쌍을 낸다. 예: min(k for k, v in d.items() if v > 3).
pick = min(k for k, v in false_counts.items() if v == 0)
print("오검출이 처음 0이 되는 SCORE_MIN:", pick)
print(f"이보다 낮게 두면 오검출이 {false_counts[0.5]}개 남는다 (0.5에서)")
