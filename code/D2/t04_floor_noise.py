"""D2 t04 — D1에서 잰 depth 노이즈로 빈 바닥의 높이 노이즈를 예측하고, 바닥 샘플로 확인해 H_MIN의 아래 끝을 정한다.

실행: python t04_floor_noise.py
- 높이 = 바닥 depth − 지금 depth다. 두 사진의 노이즈는 서로 무관하므로 높이 노이즈는 depth 노이즈보다 커진다.
- D1 노이즈(σ)는 captures/camera_setting.json의 sigma_mm(1_capture_pair.py가 D1_CHOSEN 폴더의 jitter.json에서 옮긴 값)을 읽는다.
  파일이 없거나 sigma_mm이 null이면 연습 값 0.02 mm를 쓴다. 0_make_sample.py가 연습 depth에 더하는 노이즈(SIGMA_MM)와 같은 값이다.
- 아래 바닥 샘플은 같은 σ로 만든 난수 두 장(바닥 사진, 지금 사진)의 차이다. 실제 촬영의 바닥 노이즈 확인은 2_height_map.py가 한다.
"""

import json
from pathlib import Path

import numpy as np

cfg = Path("captures/camera_setting.json")
saved = json.loads(cfg.read_text("utf-8")) if cfg.exists() else {}
sigma = saved.get("sigma_mm") or 0.02  # D1 노이즈가 없으면 연습 값 0.02(0_make_sample.py의 SIGMA_MM)

# TODO(빈칸): 높이 = 바닥 depth − 지금 depth. 두 depth의 노이즈 σ는 같고 서로 무관하다.
# 무관한 노이즈를 더하거나 빼면 분산(σ를 제곱한 값)이 더해진다. 높이 노이즈 σ_h를 σ로 나타낸 식을 넣는다. np.sqrt를 쓴다.
# 사용법: np.sqrt(값) → 제곱근. 예: np.sqrt(9) → 3.0
predicted = 2.576 * ____  # 높이 노이즈 σ_h의 2.576배. 평균 0인 정규분포에서 |값|의 99%는 σ의 2.576배 안에 든다
rng = np.random.default_rng(0)
height = rng.normal(0, sigma, (100, 100)) - rng.normal(0, sigma, (100, 100))  # 빈 바닥: 바닥 사진 − 지금 사진
measured = np.percentile(np.abs(height), 99)  # 바닥 칸 높이 절댓값의 99번째 백분위
print("D1 노이즈 σ:", sigma, "mm, 출처:", cfg if saved.get("sigma_mm") else "연습 값")
print(f"예측 99% 폭 {predicted:.2f} mm, 잰 값 {measured:.2f} mm")
print(f"H_MIN: {max(predicted, measured):.2f} mm 초과 12 mm 미만")  # 12 mm는 가장 낮은 물체
