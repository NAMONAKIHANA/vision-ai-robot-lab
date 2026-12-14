"""D2 8_mask_label — 오늘 만든 마스크를 컬러 사진에 겹쳐 보고, H_MIN을 두 배로 올렸을 때 마스크가 얼마나 달라지는지 IoU로 잰다.

실행: python 8_mask_label.py   (1_capture_pair.py로 찍은 captures의 사진을 쓴다. 카메라는 쓰지 않는다)
연습: python 8_mask_label.py sample   (python 0_make_sample.py가 만든 captures/sample의 연습 영상을 쓰고, 결과도 captures/sample 폴더에 쓴다)
결과: 터미널에 물체마다 높이·면적·IoU 표, captures/mask_overlay.png(사진 전체에 마스크를 겹친 것), captures/mask_zoom.png(물체마다 확대한 것). 아무 키나 누르면 창이 닫힌다
- 초록 = 우리 조 H_MIN으로 자른 마스크, 빨간 선 = H_MIN을 두 배로 올려 자른 마스크의 윤곽.
- 빈칸 한 줄은 t14_iou.py에서 채운 줄과 같다. 3_find_objects.py의 빈칸도 먼저 채운다.
- D3는 이 마스크를 그대로 라벨로 쓴다. D4·D5는 마스크 두 장을 견줄 때 IoU를 쓴다.
"""

import importlib
import sys
from pathlib import Path

import cv2
import numpy as np

fo = importlib.import_module("3_find_objects")  # 파일 이름이 숫자로 시작해 import 문으로는 읽지 못한다
PRACTICE = "sample" in sys.argv[1:]  # 카메라 없이 연습: 실제로 찍은 captures 파일은 건드리지 않는다
CAP = Path("captures/sample") if PRACTICE else Path("captures")
MARGIN = 25  # px. 확대 그림에서 물체 둘레에 남기는 여백
ZOOM_H = 320  # px. 확대 그림 한 칸의 높이


def iou(a: np.ndarray, b: np.ndarray) -> float:
    """두 마스크(True = 물체)가 겹치는 비율. 같으면 1, 하나도 안 겹치면 0."""
    both = (a & b).sum()
    # TODO(빈칸): 둘 중 하나라도 물체인 칸 수. t14와 같다.
    either = ____
    return float(both / either) if either else 0.0


def region(shape: tuple, contour: np.ndarray) -> np.ndarray:
    """윤곽 안쪽이 True인 마스크 한 장."""
    out = np.zeros(shape, np.uint8)
    cv2.drawContours(out, [contour], -1, 255, cv2.FILLED)
    return out > 0


def zoom_tile(view: np.ndarray, index: int, contour: np.ndarray) -> np.ndarray:
    """물체 하나를 여백과 함께 잘라 높이 ZOOM_H로 키운다."""
    x, y, w, h = cv2.boundingRect(contour)
    top, left = max(y - MARGIN, 0), max(x - MARGIN, 0)
    crop = view[top : y + h + MARGIN, left : x + w + MARGIN]
    scale = ZOOM_H / crop.shape[0]
    tile = cv2.resize(crop, (max(round(crop.shape[1] * scale), 1), ZOOM_H), interpolation=cv2.INTER_NEAREST)
    cv2.putText(tile, f"#{index}", (8, 28), cv2.FONT_HERSHEY_SIMPLEX, 0.8, (255, 255, 255), 2)
    return tile


def main() -> None:
    for name in ("3_find_objects.py", "8_mask_label.py"):
        if "_" * 4 in (Path(__file__).parent / name).read_text(encoding="utf-8"):
            raise SystemExit(f"{name}에 빈칸이 남았습니다. 빈칸을 모두 채운 뒤 다시 실행하세요.")
    floor = cv2.imread(str(CAP / "floor_depth.tiff"), cv2.IMREAD_UNCHANGED)
    depth = cv2.imread(str(CAP / "scene_depth.tiff"), cv2.IMREAD_UNCHANGED)
    color = cv2.imread(str(CAP / "scene_color.png"))
    if floor is None or depth is None or color is None:
        raise SystemExit(f"{CAP.as_posix()}에 floor_depth.tiff, scene_depth.tiff, scene_color.png가 없습니다. code/D2 폴더에서 실행했는지 보고, {'python 0_make_sample.py' if PRACTICE else '1_capture_pair.py'}를 먼저 실행하세요.")

    h_min = fo.H_MIN
    objects, _ = fo.find_objects(floor, depth)
    fo.H_MIN = h_min * 2
    higher, _ = fo.find_objects(floor, depth)
    fo.H_MIN = h_min
    if not objects:
        raise SystemExit("찾은 물체가 없습니다. 3_find_objects.py의 H_MIN, MIN_AREA와 바닥 사진을 확인하세요.")

    shape = depth.shape
    ours = [region(shape, o["contour"]) for o in objects]
    theirs = [region(shape, o["contour"]) for o in higher]

    print(f"H_MIN {h_min:g} mm로 자른 마스크와 {h_min * 2:g} mm로 자른 마스크")
    print(" #  높이(mm)  면적(px)   IoU")
    for i, (o, mine) in enumerate(zip(objects, ours)):
        best = max((iou(mine, other) for other in theirs), default=0.0)
        note = "  ← H_MIN을 올리면 없어진다" if best == 0 else ""
        print(f"#{i}  {o['height']:8.1f}  {o['area']:8.0f}  {best:5.2f}{note}")

    view = color.copy()
    green = np.zeros_like(color)
    green[:, :, 1] = 255
    all_ours = np.any(ours, axis=0)
    view[all_ours] = cv2.addWeighted(color, 0.55, green, 0.45, 0)[all_ours]  # 마스크 칸만 초록을 섞는다
    cv2.drawContours(view, [o["contour"] for o in higher], -1, (0, 0, 255), 1)
    cv2.imwrite(str(CAP / "mask_overlay.png"), view)

    tiles = [zoom_tile(view, i, o["contour"]) for i, o in enumerate(objects)]
    gap = np.full((ZOOM_H, 10, 3), 255, np.uint8)
    zoom = np.hstack([part for tile in tiles for part in (tile, gap)][:-1])
    cv2.imwrite(str(CAP / "mask_zoom.png"), zoom)
    print(f"저장: {CAP.as_posix()}/mask_overlay.png, mask_zoom.png")

    cv2.imshow("mask zoom", zoom)
    cv2.waitKey(0)
    cv2.destroyAllWindows()


if __name__ == "__main__":
    main()
