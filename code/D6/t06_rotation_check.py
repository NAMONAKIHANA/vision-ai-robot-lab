"""D6 t06 — 행렬의 왼쪽 위 3×3이 회전 행렬인지 본다. 2_to_base.py load_extrinsic의 검사 줄과 같다.

실행: python t06_rotation_check.py
"""

import numpy as np

cases = {
    "정상": [[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -1.0]],
    "숫자를 잘못 옮김": [[0.0, -1.0, 0.0], [-1.0, 0.0, 0.0], [0.0, 0.0, -0.9]],
    "좌표 방향이 뒤집힘": [[0.0, 1.0, 0.0], [1.0, 0.0, 0.0], [0.0, 0.0, 1.0]],
}
for name, rows in cases.items():
    r = np.array(rows)
    # TODO(빈칸): r에 r의 전치(r.T)를 곱한 값이 단위행렬(np.eye(3))과 같은지 묻는다. 행렬 곱은 @ 연산자다. *는 원소별 곱이라 항상 False가 나온다.
    # A @ B는 행렬 곱, A.T는 A의 전치다. 예: q @ q.T.
    same = np.allclose(r @ r.T, np.eye(3), atol=1e-3)
    det = np.linalg.det(r)
    print(f"{name}: r @ r.T = 단위행렬 {same}, 행렬식 {det:.1f}")
