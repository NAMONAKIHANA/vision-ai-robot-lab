"""D5 — 카메라 차례를 기다리는 동안 쓸 연습용 장면을 만든다. 실제 카메라 영상이 아니다. 실제 카메라(Mech-Eye NANO-GL, 높이 355 mm)에서 잰 값을 따라 만들었다.

D3 연습 사진과 같은 물체 3종(상자, 원통, 판)을 종류마다 2개씩 떨어뜨려 섞어 놓은 장면 한 장을 만든다.
D3 0_make_sample.py의 물체 모양·색을 쓴다(code/D5가 code/D3 옆에 있어야 한다).
실행: python 0_make_sample.py          연습 장면 0번 (기준 장면)
      python 0_make_sample.py 3        연습 장면 3번 (번호마다 물체 자리·각도가 다르다)
      python 0_make_sample.py touch    닿음 장면: 같은 클래스 상자 둘을 맞붙인다
      python 0_make_sample.py edge     가장자리 장면: 상자 하나를 사진 오른쪽 가장자리 2 cm 안쪽에 놓는다
결과: captures/sample/floor_depth.tiff, captures/sample/scene_color.png, captures/sample/scene_depth.tiff
연습: python 2_pick_target.py sample → python 3_check_with_depth.py sample (연습 결과도 captures/sample 폴더 안에 쓴다. D6 python 2_to_base.py sample, D8 python 2_run_all.py 번호가 이 장면을 읽는다)
- 연습 장면은 captures/sample 폴더에만 만든다. 1_capture_scene.py로 실제로 찍은 captures의 floor_depth.tiff, scene_color.png, scene_depth.tiff와 target.json, runs.csv는 건드리지 않는다. 실제로 찍은 뒤에 실행해도 된다.
- 강사 확인은 captures 폴더의 파일과 code/D5의 결과 파일만 보므로 captures/sample은 제출물로 세지 않는다.
- 실제 장비에서 잰 모습을 따라 한 것: 바닥 depth는 작업대 한쪽 끝에서 다른 쪽 끝까지 342~374 mm로 달라지고, depth 노이즈는 한 장마다 σ 0.02 mm이며,
  물체 오른쪽(+u)에는 depth가 빈 그림자 띠가 생겨 폭이 물체 높이의 0.35배다. 장면 둘레에 depth가 빈 픽셀이 흩어져 있다.
- 카메라가 물체 위 355 mm에서 내려다보므로 광축(사진 가운데)에서 먼 물체는 윗면이 바깥쪽으로 밀려 보이고 사진 가운데를 향한 옆면이 보인다. 이 연습 장면은
  그 모습을 그린다(옆면은 depth가 비고 컬러만 남는다). 계산으로 만든 모습이고 실측은 아니다.
- 물체 하나는 윗면의 일부가 번들거려 depth가 비어 있다. 종이 조각(D3 연습 사진과 같은 것)은 컬러에만 있고 높이가 없다.
"""

import importlib.util
import sys
from pathlib import Path

import cv2
import numpy as np

SAVE_DIR = Path("captures/sample")

# D3 0_make_sample.py(KINDS: 이름 → (모양, 크기 px, 높이 mm, …, 색 BGR))를 이름을 바꿔 읽는다. 이 파일과 이름이 같아 import make_sample로는 이 파일이 읽힌다.
D3_SAMPLE = Path("../D3/0_make_sample.py")
if not D3_SAMPLE.exists():
    raise SystemExit("../D3/0_make_sample.py가 없습니다. code/D5를 code/D3 옆에 두세요.")
_spec = importlib.util.spec_from_file_location("d3_sample", D3_SAMPLE)
if _spec is None or _spec.loader is None:
    raise SystemExit("../D3/0_make_sample.py를 읽을 수 없습니다.")
D3 = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(D3)
H, W, KINDS, PER_KIND = D3.H, D3.W, D3.KINDS, D3.PER_KIND

FX = 1811.6  # px. NANO-GL 초점거리
CX, CY = W / 2, H / 2  # 광축이 지나는 사진 위치 (px). 연습 값
Z0 = 355.0  # mm. 카메라에서 작업대까지 거리(홈 포즈)
PX_PER_MM = FX / Z0  # 약 5.1 px/mm. D3 KINDS의 px 크기를 이 거리에서 본 크기로 읽는다(상자 약 39 × 25 mm)
SIGMA_MM = 0.02  # depth 노이즈 표준편차(mm). 바닥 사진과 장면 사진에 따로 더한다
FLOOR_NEAR_MM, FLOOR_FAR_MM = 342.0, 374.0  # 바닥 depth가 왼쪽 위에서 오른쪽 아래로 갈수록 커진다
SHADOW_RATIO = 0.35  # 물체 오른쪽(+u)의 빈 픽셀 띠 폭 = 물체 높이 × 이 값
HOLE_COUNT = 3000  # 장면 한 장에 흩어진 빈 픽셀 수
SIDE_SHADE = 0.8  # 옆면 색은 윗면 색의 이 비율(어둡다)
GAP_PX = 100  # 물체(윗면+옆면)끼리 떨어뜨릴 최소 간격 px. 약 20 mm. D3 find_objects가 이보다 가까운 조각을 한 물체로 묶는다(GROUP_GAP_MM 15 mm)
EDGE_MM = 20.0  # edge 장면에서 상자가 사진 가장자리에서 떨어질 거리(mm)
DECOYS = [("원통", 0.6), ("판", 0.65), ("원통", 0.7), ("판", 0.55)]  # 종이 조각: (닮은 물체, 색을 바닥 회색 170으로 섞는 비율). 클수록 흐리다. 상자 색 조각은 없다: TARGET 상자의 점수가 종이에 밀리지 않게
DECOY_GAP_PX = 130  # 종이 조각 중심을 물체 윤곽에서 떨어뜨릴 거리 px
GLOSS_SHARE = 0.35  # 번들거리는 물체의 윗면에서 depth가 빈 비율


def floor_depth() -> np.ndarray:
    """기울어진 바닥 depth. 왼쪽 위 342 mm, 오른쪽 아래 374 mm."""
    u = np.arange(W, dtype=np.float32)[None, :] / (W - 1)
    v = np.arange(H, dtype=np.float32)[:, None] / (H - 1)
    return FLOOR_NEAR_MM + (FLOOR_FAR_MM - FLOOR_NEAR_MM) * (0.69 * u + 0.31 * v)


def outline(name: str, center: tuple[float, float], angle: float) -> np.ndarray:
    """바닥에 닿은 면(윤곽)의 꼭짓점 (N × 2, px)."""
    shape, size = KINDS[name][:2]
    if shape == "circle":
        t = np.linspace(0, 2 * np.pi, 48, endpoint=False)
        return np.column_stack([center[0] + size[0] / 2 * np.cos(t), center[1] + size[0] / 2 * np.sin(t)])
    return cv2.boxPoints((center, size, angle))


def shape_of(name: str, center: tuple[float, float], angle: float, floor: np.ndarray) -> dict:
    """윗면(광축에서 바깥으로 Z0÷(Z0−높이)배 밀려 보임)과, 윗면과 바닥면을 이은 윤곽(옆면 포함)을 구한다."""
    height = KINDS[name][2]
    base = outline(name, center, angle)
    zf = float(floor[int(np.clip(center[1], 0, H - 1)), int(np.clip(center[0], 0, W - 1))])
    c0 = np.array([CX, CY])
    top = c0 + (base - c0) * (zf / (zf - height))
    hull = cv2.convexHull(np.vstack([base, top]).astype(np.float32))
    return {"name": name, "height": height, "base": base, "top": top, "hull": hull.astype(np.int32)}


def band_px(height: float) -> int:
    return max(1, round(SHADOW_RATIO * height * PX_PER_MM))


def fits(shape: dict, occupied: np.ndarray) -> bool:
    """윤곽과 오른쪽 그림자 띠가 사진 안에 있고 이미 놓은 물체와 GAP_PX 넘게 떨어져 있다."""
    x, y, w, h = cv2.boundingRect(shape["hull"])
    if x < 12 or y < 12 or x + w + band_px(shape["height"]) > W - 12 or y + h > H - 12:
        return False
    canvas = np.zeros((H, W), np.uint8)
    cv2.fillPoly(canvas, [shape["hull"]], 1)
    return not (canvas & occupied).any()


def reserve(shape: dict, occupied: np.ndarray) -> None:
    canvas = np.zeros((H, W), np.uint8)
    cv2.fillPoly(canvas, [shape["hull"]], 1)
    occupied |= cv2.dilate(canvas, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (2 * GAP_PX + 1, 2 * GAP_PX + 1)))


def plan(rng: np.random.Generator, names: tuple[str, ...], variant: str | None, floor: np.ndarray) -> list[tuple[dict, int]]:
    """물체마다 (모양, 색 밝기 차이)를 정한다. 서로 GAP_PX 넘게 떨어뜨린다. touch는 상자 둘을 맞붙이고, edge는 상자 하나를 오른쪽 가장자리에 둔다."""
    occupied = np.zeros((H, W), np.uint8)
    out: list[tuple[dict, int]] = []
    queue = [name for name in names for _ in range(PER_KIND)]
    if variant == "touch" and "상자" in queue:  # 상자 둘을 긴 변 방향으로 맞붙인다. 색 밝기를 달리해 경계가 보이게 한다
        for _ in range(500):
            angle = float(rng.uniform(-45, 45))
            c1 = (float(rng.uniform(300, W - 500)), float(rng.uniform(250, H - 250)))
            step = KINDS["상자"][1][0]  # 상자 가로 px: 두 윗면이 맞닿는다
            c2 = (c1[0] + step * np.cos(np.radians(angle)), c1[1] + step * np.sin(np.radians(angle)))
            pair = [shape_of("상자", c1, angle, floor), shape_of("상자", c2, angle, floor)]
            if all(fits(s, occupied) for s in pair):
                for s, shade in zip(pair, (-20, 20)):
                    out.append((s, shade))
                    reserve(s, occupied)
                queue.remove("상자")
                queue.remove("상자")
                break
    for k, name in enumerate(queue):
        for _ in range(3000):
            angle = float(rng.uniform(-90, 90))
            if variant == "edge" and name == "상자" and k == 0:
                v = float(rng.uniform(260, H - 260))
                c = (W / 2, v)
                for _ in range(3):  # 윗면이 밀려 보이므로 몇 번 맞춘다
                    s = shape_of(name, c, angle, floor)
                    right = cv2.boundingRect(s["hull"])
                    c = (c[0] + (W - EDGE_MM * PX_PER_MM - band_px(s["height"]) - (right[0] + right[2])), v)
                center = c
            else:
                center = (float(rng.uniform(170, W - 170)), float(rng.uniform(170, H - 170)))
            s = shape_of(name, center, angle, floor)
            if fits(s, occupied):
                out.append((s, int(rng.integers(-15, 16))))
                reserve(s, occupied)
                break
        else:
            raise RuntimeError("물체를 놓을 자리를 찾지 못했습니다")
    return out


def render(shapes: list[tuple[dict, int]], floor: np.ndarray, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """(장면 컬러, 장면 depth). 윗면은 depth가 있고 옆면과 오른쪽 그림자 띠는 depth가 비며, 한 물체는 윗면 일부도 비어 있다."""
    color = np.full((H, W, 3), 170, np.uint8)
    scene = (floor + rng.normal(0, SIGMA_MM, (H, W))).astype(np.float32)
    gloss = int(rng.integers(len(shapes)))
    claimed = np.zeros((H, W), bool)
    for i, (s, shade) in enumerate(shapes):
        bgr = tuple(int(np.clip(c + shade, 0, 255)) for c in KINDS[s["name"]][-1])
        hull = np.zeros((H, W), np.uint8)
        cv2.fillPoly(hull, [s["hull"]], 1)
        top = np.zeros((H, W), np.uint8)
        cv2.fillPoly(top, [s["top"].astype(np.int32)], 1)
        k = band_px(s["height"])
        band = (cv2.dilate(hull, np.ones((1, k + 1), np.uint8), anchor=(k, 0)) > 0) & (hull == 0)
        color[hull > 0] = tuple(int(c * SIDE_SHADE) for c in bgr)
        color[top > 0] = bgr
        scene[hull > 0] = np.nan  # 옆면
        scene[top > 0] = (floor - s["height"])[top > 0] + rng.normal(0, SIGMA_MM, int(top.sum()))
        scene[band & ~claimed] = np.nan
        if i == gloss:  # 번들거리는 면: 윗면 한쪽의 depth가 빈다
            ys, xs = np.nonzero(top)
            r = np.sqrt(GLOSS_SHARE * ys.size / np.pi)
            j = int(rng.integers(ys.size))
            spot = np.zeros((H, W), np.uint8)
            cv2.circle(spot, (int(xs[j]), int(ys[j])), max(int(r), 2), 1, -1)
            scene[(spot > 0) & (top > 0)] = np.nan
        claimed |= hull > 0
    scene.flat[rng.integers(0, H * W, HOLE_COUNT)] = np.nan
    return color, scene


def edge_points(hull: np.ndarray, step: float = 40.0) -> list[tuple[float, float]]:
    """윤곽선을 따라 step px마다 찍은 점. 종이 조각이 물체 윤곽에 겹치지 않게 하는 데 쓴다."""
    pts = hull[:, 0, :].astype(float)
    out = []
    for a, b in zip(pts, np.roll(pts, -1, axis=0)):
        n = max(int(np.hypot(*(b - a)) // step), 1)
        out += [tuple(a + (b - a) * k / n) for k in range(n)]
    return out


def add_decoys(rng: np.random.Generator, color: np.ndarray, keep_out: list[tuple[float, float]]) -> None:
    """높이 없는 종이 조각을 컬러에만 칠한다. depth에는 안 나오므로 depth 방식은 물체로 안 본다. 자리를 못 찾으면 그 조각은 건너뛴다."""
    for name, mix in DECOYS:
        shape, size, *_, bgr = KINDS[name]
        bgr = tuple(int(c * (1 - mix) + 170 * mix) for c in bgr)
        for _ in range(500):
            center = (float(rng.uniform(120, W - 120)), float(rng.uniform(120, H - 120)))
            if all(np.hypot(center[0] - p[0], center[1] - p[1]) > DECOY_GAP_PX for p in keep_out):
                break
        else:
            continue
        keep_out.append(center)
        scale = float(rng.uniform(0.6, 1.0))
        if shape == "circle":
            cv2.circle(color, (round(center[0]), round(center[1])), int(size[0] * scale) // 2, bgr, -1)
        else:
            corners = cv2.boxPoints((center, (size[0] * scale, size[1] * scale), float(rng.uniform(-90, 90)))).astype(np.int32)
            cv2.fillPoly(color, [corners], bgr)


def make_scene(seed: int, names: tuple[str, ...] = tuple(KINDS), variant: str | None = None) -> tuple[np.ndarray, np.ndarray, np.ndarray]:
    """(바닥 depth, 장면 컬러, 장면 depth). names에 있는 종류만 PER_KIND개씩 놓는다."""
    rng = np.random.default_rng(100 + seed)  # D3 연습 사진(시드 0)과 다른 물체 자리
    floor = floor_depth()
    floor_shot = (floor + rng.normal(0, SIGMA_MM, (H, W))).astype(np.float32)
    floor_shot.flat[rng.integers(0, H * W, HOLE_COUNT)] = np.nan
    shapes = plan(rng, names, variant, floor)
    color, scene = render(shapes, floor, rng)
    add_decoys(np.random.default_rng(1000 + seed), color, [p for s, _ in shapes for p in edge_points(s["hull"])])
    return floor_shot, color, scene


def main() -> None:
    arg = sys.argv[1] if len(sys.argv) > 1 else "0"
    variant = arg if arg in ("touch", "edge") else None
    if variant is None and not (arg.isdigit()):
        raise SystemExit("사용법: python 0_make_sample.py [번호 | touch | edge]   번호는 0 이상의 정수. 예: python 0_make_sample.py 1")
    seed = {"touch": 20, "edge": 21}.get(arg, 0) if variant else int(arg)
    floor, color, depth = make_scene(seed, variant=variant)
    SAVE_DIR.mkdir(parents=True, exist_ok=True)
    cv2.imwrite(str(SAVE_DIR / "floor_depth.tiff"), floor)
    cv2.imwrite(str(SAVE_DIR / "scene_color.png"), color)
    cv2.imwrite(str(SAVE_DIR / "scene_depth.tiff"), depth)
    print(f"연습용 장면 {arg} 저장:", SAVE_DIR.resolve())


if __name__ == "__main__":
    main()
