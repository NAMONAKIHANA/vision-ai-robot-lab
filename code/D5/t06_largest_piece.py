"""D5 t06 — 마스크가 여러 조각이면 가장 큰 조각만 쓴다. 2_pick_target.py measure()의 윤곽 고르기와 같다.

실행: python t06_largest_piece.py
"""

import cv2
import numpy as np

mask = np.zeros((100, 100), np.uint8)
cv2.rectangle(mask, (60, 50), (89, 89), 1, -1)  # 큰 조각 30 × 40 px (윤곽선 면적은 29 × 39 = 1131)
cv2.rectangle(mask, (10, 80), (14, 84), 1, -1)  # 작은 조각 5 × 5 px

contours, _ = cv2.findContours(mask, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
print("조각 수:", len(contours))
# TODO(빈칸): 윤곽선 면적(cv2.contourArea)이 가장 큰 조각 하나를 고른다. max의 key를 쓴다.
# 사용법: max(목록, key=함수)는 목록에서 함수 값이 가장 큰 원소 하나를 돌려준다. 예: max(words, key=len). cv2.contourArea(윤곽)는 윤곽 하나의 면적을 돌려준다.
contour = ____
(u, v), _, _ = cv2.minAreaRect(contour)
print(f"고른 조각 면적 {cv2.contourArea(contour):.0f}  중심 u {u:.1f}  v {v:.1f}")
