"""D2 — 카메라 차례를 기다리는 동안 쓸 연습용 영상을 만든다. 실제 카메라 영상이 아니다. 실습실 카메라(Mech-Eye NANO-GL, 높이 355 mm)에서 잰 값을 따라 만들었다.

실행: cd code/D2 한 뒤 python 0_make_sample.py   (다른 폴더에서 실행하면 그 폴더에 captures가 따로 생기므로 막는다)
결과: captures/sample/floor_depth.tiff, scene_color.png, scene_depth.tiff, camera_setting.json
      captures/sample/scenes/<과제 이름>_depth.tiff, <과제 이름>_color.png (7_scene_runs.py sample이 읽는 장면 과제용 연습 장면 11개, 바닥은 floor_depth.tiff를 같이 쓴다)
      captures/sample/scenes/center_*, edge_* (가장 높은 물체 하나만 화면 가운데·가장자리에 놓은 연습 장면 2개. 3_find_objects.py center sample, edge sample이 읽는다)
연습: python 2_height_map.py sample, python 3_find_objects.py sample, python 4_live_find.py sample (연습 결과도 captures/sample 폴더에 쓴다)
- 연습 영상은 captures/sample 폴더에만 만든다. 1_capture_pair.py로 실제로 찍은 captures/floor_depth.tiff, scene_color.png, scene_depth.tiff는 건드리지 않는다. 실제로 찍은 뒤에 실행해도 된다.
- 실습실에서 잰 모습을 따라 한 것: 바닥 depth는 작업대 한쪽 끝에서 다른 쪽 끝까지 342~374 mm로 달라진다. depth 노이즈는 한 장마다 σ 0.02 mm이고,
  센서가 가진 고정 무늬(±0.25 mm)는 바닥 사진과 장면 사진에 똑같이 들어 있어 빼면 사라진다. 물체 오른쪽(+u)에는 depth가 빈 그림자 띠가 생기고, 폭은 물체 높이의 0.35배다.
- 장면에는 물체 3개 말고도 얇은 카드(0.76 mm), 얇은 판(3.2 mm), 작은 부스러기와 낱개 튄 점이 있다. 물체가 아니다.
- RULER_MM은 연습에서 「자로 잰 높이」로 쓰는 값이다. 만든 높이와 0.5 mm 안팎으로 일부러 다르다. 자는 눈금 0.5 mm로 읽으므로 사람이 잰 값은 이만큼 틀린다.
"""

import json
from pathlib import Path

import cv2
import numpy as np

SAVE_DIR = Path("captures/sample")
H, W = 1024, 1280  # Mech-Eye NANO-GL 영상 크기
FX = 1811.6  # px. NANO-GL 초점거리
Z0 = 355.0  # mm. 카메라에서 작업대까지 거리(홈 포즈). 아래 PX_PER_MM은 이 거리에서의 값이다
PX_PER_MM = FX / Z0  # mm를 픽셀로 바꾸는 비율. 약 5.1 px/mm
SIGMA_MM = 0.02  # depth 픽셀마다 더하는 노이즈의 표준편차(mm). 바닥 사진과 장면 사진에 따로 더한다
PATTERN_MM = 0.25  # 센서 고정 무늬의 크기(±mm). 바닥 사진과 장면 사진에 똑같이 더해져서 높이에서는 사라진다
FLOOR_NEAR_MM, FLOOR_FAR_MM = 342.0, 374.0  # 바닥 depth가 왼쪽 위에서 오른쪽 아래로 갈수록 커진다
SHADOW_RATIO = 0.35  # 물체 오른쪽(+u)의 빈 픽셀 띠 폭 = 물체 높이 × 이 값
HOLE_COUNT = 3000  # 한 장에 흩어진 빈 픽셀 수

# 물체: (중심 (u, v) px, (가로, 세로) mm, 각도°, 높이 mm, 색 BGR)
OBJECTS = [
    ((400, 350), (52, 28), 30, 25.0, (40, 40, 200)),
    ((880, 600), (44, 28), 0, 39.6, (200, 120, 40)),
    ((480, 760), (58, 18), -60, 15.5, (40, 160, 40)),
]
RULER_MM = [25.5, 39.0, 15.0]  # 연습에서 「자로 잰 높이」. OBJECTS 순서. 만든 높이와 −0.5, +0.6, +0.5 mm 다르다
CARD = ((1000, 230), (85.6, 54.0), 8, 0.76, (235, 235, 235))  # 신용카드 크기, 두께 0.76 mm. 물체가 아니다
PLATE = ((1000, 880), (50, 35), -12, 3.2, (60, 60, 60))  # 얇은 판 3.2 mm. 물체가 아니다
DEBRIS_COUNT = 12  # 부스러기 개수(30~400 px). 그림자 띠 바로 옆에 흩어진다
SHINE_HOLE_RATE = 0.025  # shine 장면에서 반짝이는 물체 윗면의 빈 픽셀 비율
SPECK_COUNT = 40  # 가장자리 근처의 1~2 픽셀짜리 튄 점. 열기(작은 점 지우기)가 지운다
SIDE_MARGIN = 24  # 부스러기가 영상 가장자리와 구석 바닥 칸(2_height_map.py가 읽는 곳)에서 떨어질 거리 px
CORNERS = [(int(0.05 * (H - 1)), int(0.05 * (W - 1))), (int(0.05 * (H - 1)), int(0.95 * (W - 1))),
           (int(0.95 * (H - 1)), int(0.05 * (W - 1))), (int(0.95 * (H - 1)), int(0.95 * (W - 1)))]

# 장면 과제(7_scene_runs.py)용 연습 장면. 물체: item(중심 px, (가로, 세로) mm, 각도°, 윗면 높이 mm, 색)
A_COLOR, B_COLOR, C_COLOR = (40, 40, 200), (200, 120, 40), (40, 160, 40)


def item(center, size, angle, top, color, **extra):
    return {"c": center, "size": size, "ang": angle, "top": top, "color": color, **extra}


def gap_scene(gap_mm: float) -> list[dict]:
    """같은 크기 두 물체를 가로로 놓는다. 왼쪽 물체가 낮고 오른쪽이 높다."""
    step = (40 + gap_mm) * PX_PER_MM
    return [item((500, 520), (40, 30), 0, 25.0, A_COLOR), item((500 + step, 520), (40, 30), 0, 39.6, B_COLOR)]


TASK_SCENES = {
    "gap0": gap_scene(0),
    "gap10": gap_scene(10),
    "gap15": gap_scene(15),
    "gap20": gap_scene(20),
    "sheet_thin": [item((640, 420), (150, 110), 0, 3.0, (150, 150, 150)), item((640, 420), (44, 28), 0, 3.0 + 39.6, B_COLOR),
                   item((250, 850), (52, 28), 0, 25.0, A_COLOR)],
    "sheet_thick": [item((640, 420), (150, 110), 0, 8.0, (150, 150, 150)), item((640, 420), (44, 28), 0, 8.0 + 39.6, B_COLOR),
                    item((250, 850), (52, 28), 0, 25.0, A_COLOR)],
    "shine": [item((450, 450), (44, 28), 0, 39.6, B_COLOR, shine=True), item((900, 650), (40, 30), 0, 25.0, A_COLOR)],
    "stack": [item((640, 512), (52, 28), 0, 25.0, A_COLOR), item((640, 512), (36, 22), 0, 25.0 + 15.5, C_COLOR)],
    "shadow": [item((500, 520), (52, 28), 0, 40.0, B_COLOR), item((500 + (26 + 3 + 9) * PX_PER_MM, 520), (18, 30), 0, 12.0, C_COLOR)],
    "stand": [item((640, 512), (28, 18), 20, 52.0, A_COLOR)],
    "many": [item(c, (36, 26), a, h, col) for c, a, h, col in (  # 놓은 개수 5 = 연습 PLACED_COUNT 3 + 2
        ((300, 280), 0, 20.0, A_COLOR), ((700, 260), 25, 30.0, B_COLOR), ((1050, 330), 0, 15.5, C_COLOR),
        ((330, 700), -30, 25.0, B_COLOR), ((720, 720), 0, 39.6, A_COLOR))],
}
# 3_find_objects.py center sample, edge sample이 읽는 연습 장면. 물체 #1(가장 높은 39.6 mm) 하나만 같은 방향으로 가운데, 가장자리에 놓는다
POSITION_SCENES = {
    "center": [item((640, 512), OBJECTS[1][1], OBJECTS[1][2], OBJECTS[1][3], OBJECTS[1][4])],
    "edge": [item((1130, 880), OBJECTS[1][1], OBJECTS[1][2], OBJECTS[1][3], OBJECTS[1][4])],
}


def floor_depth() -> np.ndarray:
    """기울어진 바닥 depth. 왼쪽 위 342 mm, 오른쪽 아래 374 mm."""
    u = np.arange(W, dtype=np.float32)[None, :] / (W - 1)
    v = np.arange(H, dtype=np.float32)[:, None] / (H - 1)
    return FLOOR_NEAR_MM + (FLOOR_FAR_MM - FLOOR_NEAR_MM) * (0.69 * u + 0.31 * v)


def sensor_pattern() -> np.ndarray:
    """바닥 사진과 장면 사진에 똑같이 더해지는 고정 무늬(mm). 가장 큰 값이 ±PATTERN_MM."""
    smooth = cv2.GaussianBlur(np.random.default_rng(42).normal(0, 1, (H, W)).astype(np.float32), (0, 0), 60)
    return (smooth / np.abs(smooth).max() * PATTERN_MM).astype(np.float32)


def box_px(it: dict) -> np.ndarray:
    size = (it["size"][0] * PX_PER_MM, it["size"][1] * PX_PER_MM)
    return cv2.boxPoints((it["c"], size, it["ang"])).astype(np.int32)


def paint(items: list[dict]) -> tuple[np.ndarray, np.ndarray, list[np.ndarray]]:
    """높이(mm), 색, 물체마다의 칸을 만든다. 나중에 쓴 물체가 위에 그려진다. 그림자 띠도 여기서 만든다."""
    height = np.zeros((H, W), np.float32)
    color = np.full((H, W, 3), 170, np.uint8)
    masks = []
    for it in items:
        one = np.zeros((H, W), np.uint8)
        cv2.fillPoly(one, [box_px(it)], 255)
        height[one > 0] = it["top"]
        color[one > 0] = it["color"]
        masks.append(one)
    return height, color, masks


def shadow_band(items: list[dict], height: np.ndarray, masks: list[np.ndarray]) -> np.ndarray:
    """카메라와 투사기가 어긋나 생기는 빈 픽셀. 물체 오른쪽(+u) 가장자리에서 폭 = 높이 × SHADOW_RATIO. 더 높은 곳에는 생기지 않는다."""
    band = np.zeros((H, W), bool)
    for it, one in zip(items, masks):
        k = max(1, round(SHADOW_RATIO * it["top"] * PX_PER_MM))
        grown = cv2.dilate(one, np.ones((1, k + 1), np.uint8), anchor=(k, 0)) > 0
        band |= grown & (one == 0) & (height < it["top"] - 0.01)
    return band


def keepout(items: list[dict]) -> np.ndarray:
    """부스러기를 놓으면 안 되는 곳: 물체와 그림자 띠 둘레, 영상 가장자리, 구석 바닥 칸."""
    height, _, masks = paint(items)
    area = (height > 0) | shadow_band(items, height, masks)
    area = cv2.dilate(area.astype(np.uint8), np.ones((31, 31), np.uint8)) > 0
    area[:SIDE_MARGIN] = area[-SIDE_MARGIN:] = True
    area[:, :SIDE_MARGIN] = area[:, -SIDE_MARGIN:] = True
    for v, u in CORNERS:
        area[max(v - 40, 0):v + 41, max(u - 40, 0):u + 41] = True
    return area


def scatter_debris(items: list[dict], rng: np.random.Generator, count: int) -> list[dict]:
    """물체 오른쪽 그림자 띠 바로 바깥에 부스러기(30~400 px, 높이 4~9 mm)를 흩뿌린다. 일부는 다른 쪽에도 놓는다."""
    blocked = keepout(items)
    taken = np.zeros((H, W), bool)
    out = []
    tries = 0
    while len(out) < count and tries < 4000:
        tries += 1
        base = items[int(rng.integers(len(items)))]
        reach = base["size"][0] * PX_PER_MM / 2 + SHADOW_RATIO * base["top"] * PX_PER_MM + 40
        near_shadow = len(out) % 3 != 2
        u = base["c"][0] + (rng.uniform(reach - 10, reach + 90) if near_shadow else rng.uniform(-reach - 120, reach + 120))
        v = base["c"][1] + rng.uniform(-110, 110)
        area = rng.uniform(30, 400)
        ratio = rng.uniform(0.5, 1.0)
        a = (area / (np.pi * ratio)) ** 0.5  # 긴 반지름
        if not (0 <= int(v) < H and 0 <= int(u) < W) or blocked[int(v), int(u)] or taken[int(v), int(u)]:
            continue
        spot = np.zeros((H, W), np.uint8)
        cv2.ellipse(spot, (int(u), int(v)), (max(round(a), 2), max(round(a * ratio), 2)), float(rng.uniform(0, 180)), 0, 360, 255, -1)
        if (spot > 0).sum() < 30 or (blocked & (spot > 0)).any():
            continue
        taken |= cv2.dilate(spot, np.ones((41, 41), np.uint8)) > 0
        out.append(item((u, v), (0, 0), 0, float(rng.uniform(4, 9)), (int(rng.integers(40, 110)),) * 3, spot=spot))
    return out


def render(items: list[dict], seed: int, floor: np.ndarray, pattern: np.ndarray, debris: int = 0, specks: int = 0) -> tuple[np.ndarray, np.ndarray]:
    """장면 depth와 색을 만든다. items = 물체(그림자 띠가 생긴다). 부스러기는 부스러기 놓는 곳을 피해 따로 흩뿌린다."""
    rng = np.random.default_rng(seed)
    height, color, masks = paint(items)
    band = shadow_band(items, height, masks)
    extras = scatter_debris(items, rng, debris) if debris else []
    for e in extras:
        spot = e["spot"]
        height[spot > 0] = e["top"]
        color[spot > 0] = e["color"]
        k = max(1, round(SHADOW_RATIO * e["top"] * PX_PER_MM))
        band |= (cv2.dilate(spot, np.ones((1, k + 1), np.uint8), anchor=(k, 0)) > 0) & (spot == 0) & (height < e["top"] - 0.01)
    if specks:  # 물체 가장자리 근처 1~2 픽셀 튄 점
        edge = (cv2.dilate((height > 0).astype(np.uint8), np.ones((41, 41), np.uint8)) > 0) & (height == 0) & ~band
        edge[:SIDE_MARGIN] = edge[-SIDE_MARGIN:] = False
        edge[:, :SIDE_MARGIN] = edge[:, -SIDE_MARGIN:] = False
        vs, us = np.nonzero(edge)
        for i in rng.choice(vs.size, specks, replace=False):
            size = int(rng.integers(1, 3))
            height[vs[i]:vs[i] + size, us[i]:us[i] + size] = rng.uniform(6, 12)
    scene = (floor - height + pattern + rng.normal(0, SIGMA_MM, (H, W))).astype(np.float32)
    scene[band] = np.nan
    for it, one in zip(items, masks):
        if it.get("shine"):  # 반짝이는 면: 빛이 직접 닿는 띠에서 depth가 비고, 면 곳곳도 SHINE_HOLE_RATE만큼 빈다
            stripe = np.zeros((H, W), np.uint8)
            cv2.fillPoly(stripe, [cv2.boxPoints((it["c"], (30, it["size"][1] * PX_PER_MM * 1.4), it["ang"])).astype(np.int32)], 255)
            scene[(stripe > 0) & (one > 0)] = np.nan
            scene[(one > 0) & (rng.random((H, W)) < SHINE_HOLE_RATE)] = np.nan
    scene.flat[rng.integers(0, H * W, HOLE_COUNT)] = np.nan
    return scene, color


def main() -> None:
    if not Path("2_height_map.py").exists():
        raise SystemExit("code/D2 폴더에서 실행하세요. 터미널에서 cd code/D2 한 뒤 python 0_make_sample.py를 다시 실행합니다.")
    floor = floor_depth()
    pattern = sensor_pattern()
    floor_rng = np.random.default_rng(0)
    floor_shot = (floor + pattern + floor_rng.normal(0, SIGMA_MM, (H, W))).astype(np.float32)
    floor_shot.flat[floor_rng.integers(0, H * W, HOLE_COUNT)] = np.nan

    main_items = [item(c, s, a, h, col) for c, s, a, h, col in OBJECTS]
    thin_items = [item(*CARD[:2], CARD[2], CARD[3], CARD[4]), item(*PLATE[:2], PLATE[2], PLATE[3], PLATE[4])]
    scene, color = render(main_items + thin_items, 1, floor, pattern, debris=DEBRIS_COUNT, specks=SPECK_COUNT)

    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    (SAVE_DIR / "scenes").mkdir(exist_ok=True)
    cv2.imwrite(str(SAVE_DIR / "floor_depth.tiff"), floor_shot)
    cv2.imwrite(str(SAVE_DIR / "scene_depth.tiff"), scene)
    cv2.imwrite(str(SAVE_DIR / "scene_color.png"), color)
    for i, (task, items) in enumerate({**TASK_SCENES, **POSITION_SCENES}.items()):
        depth, shot = render(items, 100 + i, floor, pattern, debris=8, specks=20)
        cv2.imwrite(str(SAVE_DIR / "scenes" / f"{task}_depth.tiff"), depth)
        cv2.imwrite(str(SAVE_DIR / "scenes" / f"{task}_color.png"), shot)
    # 실제 촬영에서는 1_capture_pair.py가 D1 폴더의 jitter.json으로 만드는 파일이다. 연습에서는 위 SIGMA_MM을 D1 노이즈 자리에 넣는다
    setting = {"source": "연습: 0_make_sample.py의 SIGMA_MM", "exposure_ms": None, "surface_smoothing": None,
               "sigma_mm": SIGMA_MM, "d1_jitter": None}
    (SAVE_DIR / "camera_setting.json").write_text(json.dumps(setting, indent=2, ensure_ascii=False), encoding="utf-8")
    print("연습용 영상 저장:", SAVE_DIR.resolve())
    print("실습 2 연습: python 2_height_map.py sample / 실습 3 연습: python 3_find_objects.py sample / 실습 5 연습: python 4_live_find.py sample")


if __name__ == "__main__":
    main()
