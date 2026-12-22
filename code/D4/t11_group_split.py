"""D4 t11 — 번호가 이어지는 사진을 GROUP장씩 촬영 묶음으로 묶고, 묶음 단위로 검증용을 고른다. photo_dataset.py의 split_group() 첫 줄들과 같은 계산.

실행: python t11_group_split.py
"""

GROUP = 4  # 연달아 찍은 사진 4장을 한 묶음으로 본다
EVERY = 4  # 묶음 4개마다 1개를 검증용으로 둔다

kept = [f"s{n:03d}" for n in range(20)]  # 뺀 사진을 제외하고 남은 사진 20장
group_of = {}
for i, shot in enumerate(kept):
    # TODO(빈칸): 사진의 순번 i가 속한 묶음 번호 (0번 묶음 = 0~3번째 사진). 정수 나눗셈을 쓴다.
    group_of[shot] = i // GROUP
val = [s for s in kept if group_of[s] % EVERY == EVERY - 1]
a, b = kept.index(val[0]), kept.index(val[-1])
buffer = [kept[a - 1], kept[b + 1]]  # 검증용 묶음 앞뒤 1장은 학습에도 검증에도 쓰지 않는다
train = [s for s in kept if s not in val + buffer]
print("검증용:", val)
print("완충:", buffer)
print(f"학습 {len(train)}, 검증 {len(val)}, 완충 {len(buffer)}")
