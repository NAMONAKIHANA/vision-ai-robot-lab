"""D5 t01 — 모델의 오류 합(미검출 + 오분류 + 오검출)을 구한다. 조 model.pt는 오류 합이 가장 작은 것으로 고른다.

실행: python t01_error_sum.py
"""

# (이름, 미검출, 오분류, 오검출, 마스크 평균 IoU). 연습용 숫자다
models = [
    ("민수", 2, 1, 1, 0.81),
    ("지연", 1, 1, 2, 0.88),
    ("태호", 3, 0, 1, 0.90),
    ("서윤", 2, 2, 1, 0.92),
]


def errors(m):
    # TODO(빈칸): 미검출 m[1], 오분류 m[2], 오검출 m[3]을 더한 오류 합을 돌려준다.
    return ____


for m in models:
    print(m[0], "오류 합", errors(m))
best = min(models, key=errors)
print("오류 합이 가장 작은 모델:", best[0])
print("(동점이면 앞의 것: t02에서 가른다)")
