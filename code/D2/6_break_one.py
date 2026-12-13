"""D2 6_break_one — 찍어 둔 바닥·장면 depth 한 곳을 일부러 망가뜨려 물체 찾기가 어느 단계에서 처음 달라지는지 본다.

실행: python 6_break_one.py all   (3_find_objects.py 빈칸을 먼저 채운다. 카메라는 쓰지 않는다)
      python 6_break_one.py sheet   (한 가지만. 이름은 아래 CASES)
      python 6_break_one.py blind   (조원이 실행한다. 고장 하나를 시간으로 뽑은 시드로 정하고, 크기도 범위 안에서 그때그때 뽑는다. 어느 고장인지 숨기고 마스크와 개수만 보여 준다)
      python 6_break_one.py guess tilt   (blind로 본 고장을 맞혀 본다. 맞든 틀리든 정답 고장과 크기, 시드를 알려 준다)
      python 6_break_one.py blind 7   (시드를 직접 주면 같은 고장·크기가 다시 나온다)
연습: 위 명령 끝에 sample을 붙인다(captures/sample의 연습 영상을 쓰고 결과도 거기에 쓴다)
결과: 터미널에 단계별 표, captures/break_<이름>_mask.png, captures/break_base_mask.png(고장 없는 기준 마스크), captures/failure_log.csv(고장 한 가지당 한 줄, 다시 실행하면 그 줄을 바꾼다)
- 기준(고장 없음)은 3_find_objects.py의 H_MIN, MIN_AREA로 찾은 결과다. 단계 비교는 기준과 25% 넘게 달라지면 「달라짐」이다.
  단, 유효 픽셀 비율은 기준의 3% 이상이거나 3%p 이상 달라지면 「달라짐」이다(둘 중 작은 쪽). 바닥 노이즈는 물체가 없는 바닥 픽셀 전부로 잰다.
- blind의 크기 범위는 BLIND_RANGES다. 이름 지정 실행(all, sheet …)은 맨 위 상수 값 그대로다.
- 빈칸 두 줄은 고장을 만드는 줄이다. 값은 맨 위 상수(SHEET_MM 등)를 바꿔 볼 수 있다.
"""

import csv
import importlib
import json
import sys
import time
from pathlib import Path

import cv2
import numpy as np

fo = importlib.import_module("3_find_objects")  # 파일 이름이 숫자로 시작해 import 문으로는 읽지 못한다
ARGS = [a for a in sys.argv[1:] if a != "sample"]
PRACTICE = len(ARGS) < len(sys.argv) - 1  # 카메라 없이 연습: 실제로 찍은 captures 파일은 건드리지 않는다
CAP = Path("captures/sample") if PRACTICE else Path("captures")
LOG_PATH = CAP / "failure_log.csv"
LOG_FIELDS = ["case", "first_stage", "valid_pct", "noise_p99_mm", "mask_px", "open_px", "blobs", "count", "heights_mm"]

SHEET_MM = 8.0  # 바닥을 찍은 뒤 작업대에 깐 판의 두께 (mm)
TILT_MM = 6.0  # 바닥 사진이 왼쪽 끝과 오른쪽 끝에서 달라진 폭 (mm). 작업대나 카메라가 움직였다
NOISE_SIGMA_MM = 3.0  # 노출이 짧아 장면 depth에 더해진 노이즈의 표준편차 (mm)
HOLE_RATE = 0.05  # 반사나 강한 빛으로 장면 depth가 비어 버린 픽셀의 비율
BLIND_RANGES = {"SHEET_MM": (3.0, 12.0), "TILT_MM": (3.0, 12.0), "NOISE_SIGMA_MM": (1.0, 4.0), "HOLE_RATE": (0.03, 0.10)}  # blind가 크기를 뽑는 범위
BLIND_SIZE = {"sheet": "SHEET_MM", "tilt": "TILT_MM", "noise": "NOISE_SIGMA_MM", "holes": "HOLE_RATE"}  # 크기가 있는 고장과 그 상수
FLOOR_PAD_PX = 31  # 바닥이 아닌 곳(물체, 얇은 판, 부스러기) 둘레로 더 빼는 폭 px (바닥 노이즈를 잴 때)
CASES = {
    "sheet": "바닥을 찍은 뒤 작업대에 두께 SHEET_MM의 판을 깔았다",
    "tilt": "바닥을 찍은 뒤 작업대가 한쪽으로 TILT_MM 기울었다",
    "noise": "노출이 짧아 장면 depth 노이즈가 커졌다",
    "holes": "반사나 강한 빛으로 장면 depth의 일부가 비었다",
    "floor_object": "바닥을 찍을 때 가장 큰 물체가 이미 놓여 있었다",
    "flat_floor": "바닥 사진 대신 「바닥은 평평하다」며 한 값(중앙값)을 쓴다",
}
STAGES = ["유효 픽셀 비율", "바닥 노이즈", "H_MIN 마스크 칸", "opening 뒤 칸", "덩어리 수", "찾은 개수", "높이 중앙값"]


def floor_pixels(height: np.ndarray, valid: np.ndarray) -> np.ndarray:
    """바닥 픽셀 표시. 높이가 바닥 중앙값에서 0.3 mm(또는 흔들림의 5배)보다 벗어난 곳을 물체 등으로 보고, 그 둘레 FLOOR_PAD_PX까지 뺀다."""
    mid = float(np.median(height[valid]))
    spread = 1.4826 * float(np.median(np.abs(height[valid] - mid)))  # 흔들림의 크기(중앙 절대 편차)
    away = (valid & (np.abs(height - mid) > max(0.3, 5 * spread))).astype(np.uint8)
    return valid & (cv2.dilate(away, np.ones((FLOOR_PAD_PX, FLOOR_PAD_PX), np.uint8)) == 0)


def measure(floor: np.ndarray, depth: np.ndarray, floor_px: np.ndarray | None = None) -> dict:
    """한 쌍의 바닥·장면 depth로 단계마다의 수를 센다. floor_px는 바닥 노이즈를 잴 픽셀이다. 기준 장면에서 정해 고장 장면에도 같은 곳을 쓴다."""
    valid = np.isfinite(floor) & np.isfinite(depth) & (floor > 0) & (depth > 0)
    height = np.where(valid, floor - depth, 0).astype(np.float32)
    if floor_px is None:
        floor_px = floor_pixels(height, valid)
    sample = height[floor_px & valid]
    noise = float(np.percentile(np.abs(sample), 99)) if sample.size else float("nan")
    raw = (height > fo.H_MIN).astype(np.uint8) * 255
    opened = cv2.morphologyEx(raw, cv2.MORPH_OPEN, fo.KERNEL)
    contours, _ = cv2.findContours(opened, cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    objects, _ = fo.find_objects(floor, depth)
    return {"valid_pct": round(100 * float(valid.mean()), 1), "noise_p99_mm": round(noise, 2), "mask_px": int((raw > 0).sum()),
            "open_px": int((opened > 0).sum()), "blobs": len(contours), "count": len(objects),
            "heights_mm": " ".join(f"{o['height']:.1f}" for o in objects), "opened": opened, "objects": objects, "floor_px": floor_px}


def differs(base: float, now: float) -> bool:
    """기준보다 25% 넘게 달라졌는지. 기준이 0에 가까우면 작은 값 하나로 판정하지 않게 바닥을 둔다."""
    return abs(now - base) > 0.25 * max(abs(base), 100.0)


def stage_flags(base: dict, now: dict) -> list[bool]:
    """STAGES 순서대로 기준과 달라졌는지."""
    hb, hn = (list(map(float, m["heights_mm"].split())) for m in (base, now))
    return [abs(now["valid_pct"] - base["valid_pct"]) >= min(0.03 * abs(base["valid_pct"]), 3.0), now["noise_p99_mm"] > 2 * base["noise_p99_mm"] + 0.5,
            differs(base["mask_px"], now["mask_px"]), differs(base["open_px"], now["open_px"]), now["blobs"] != base["blobs"],
            now["count"] != base["count"], len(hn) != len(hb) or any(abs(a - b) > 3 for a, b in zip(hb, hn))]


def inject(case: str, floor: np.ndarray, depth: np.ndarray, base: dict, rng: np.random.Generator) -> tuple[np.ndarray, np.ndarray]:
    """고장 하나를 만든다. (바닥, 장면)을 돌려준다."""
    w = depth.shape[1]
    if case == "sheet":
        # TODO(빈칸 1): 판을 깔면 표면이 카메라에 SHEET_MM만큼 가까워진다. depth는 카메라에서의 거리다. 판을 깐 장면 depth를 만든다.
        return floor, ____
    if case == "tilt":
        return floor + np.linspace(0, TILT_MM, w, dtype=np.float32)[None, :], depth
    if case == "noise":
        return floor, depth + rng.normal(0, NOISE_SIGMA_MM, depth.shape).astype(np.float32)
    if case == "holes":
        broken = depth.copy()
        broken[rng.random(depth.shape) < HOLE_RATE] = np.nan
        return floor, broken
    if case == "floor_object":
        if not base["objects"]:
            raise SystemExit("기준에서 물체를 못 찾아 이 고장은 만들 수 없습니다. 3_find_objects.py가 물체를 찾는지 먼저 확인하세요.")
        x, y, bw, bh = cv2.boundingRect(max(base["objects"], key=lambda o: o["area"])["contour"])
        region = (slice(y, y + bh), slice(x, x + bw))
        broken = floor.copy()
        # TODO(빈칸 2): 그 자리에 물체가 놓인 채 찍은 바닥 사진은 그 자리가 물체 윗면까지 가까운 depth다. 장면 depth의 같은 자리(region)를 넣는다.
        broken[region] = ____
        return broken, depth
    return np.full_like(floor, np.nanmedian(floor[floor > 0])), depth  # flat_floor


def load() -> tuple[np.ndarray, np.ndarray]:
    paths = [CAP / "floor_depth.tiff", CAP / "scene_depth.tiff"]
    missing = [p for p in paths if not p.exists()]
    if missing:
        how = "python 0_make_sample.py를 먼저 실행하세요" if PRACTICE else "1_capture_pair.py를 먼저 실행하세요"
        raise SystemExit(f"{', '.join(p.as_posix() for p in missing)}가 없습니다. {how}. 터미널이 code/D2 폴더인지도 확인하세요.")
    floor, depth = (cv2.imread(str(p), cv2.IMREAD_UNCHANGED) for p in paths)
    if floor is None or depth is None or floor.shape != depth.shape:
        raise SystemExit("바닥·장면 depth를 읽지 못했거나 크기가 다릅니다. 1_capture_pair.py를 다시 실행하세요.")
    return floor, depth


def write_log(row: dict) -> None:
    rows = []
    if LOG_PATH.exists():
        with LOG_PATH.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["case"] != row["case"]]
    rows.append({k: row[k] for k in LOG_FIELDS})
    with LOG_PATH.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=LOG_FIELDS)
        writer.writeheader()
        writer.writerows(rows)


def run_case(case: str, floor: np.ndarray, depth: np.ndarray, base: dict, seed: int = 0, quiet: bool = False) -> None:
    bad_floor, bad_depth = inject(case, floor, depth, base, np.random.default_rng(seed))
    now = measure(bad_floor, bad_depth, base["floor_px"])
    cv2.imwrite(str(CAP / f"break_{'blind' if quiet else case}_mask.png"), now["opened"])
    flags = stage_flags(base, now)
    first = next((s for s, f in zip(STAGES, flags) if f), "달라진 것 없음")
    if quiet:
        print(f"찾은 개수 {now['count']}개, 높이(mm) {now['heights_mm'] or '-'}")
        print(f"유효 픽셀 {now['valid_pct']}%, 바닥 노이즈 99% {now['noise_p99_mm']} mm")
        print(f"마스크 그림: {CAP.as_posix()}/break_blind_mask.png")
        return
    print(f"\n[{case}] {CASES[case]}")
    print(f"{'단계':<14}{'기준':>10}{'고장':>10}  판단")
    values = [("valid_pct", "유효 픽셀 비율"), ("noise_p99_mm", "바닥 노이즈"), ("mask_px", "H_MIN 마스크 칸"), ("open_px", "opening 뒤 칸"),
              ("blobs", "덩어리 수"), ("count", "찾은 개수")]
    for (key, label), flag in zip(values, flags):
        print(f"{label:<14}{base[key]:>10}{now[key]:>10}  {'달라짐' if flag else '같음'}")
    print(f"높이(mm) 기준 {base['heights_mm'] or '-'} / 고장 {now['heights_mm'] or '-'}  ({'달라짐' if flags[-1] else '같음'})")
    print(f"먼저 달라진 단계: {first}")
    write_log({"case": case, "first_stage": first, **{k: now[k] for k in LOG_FIELDS[2:]}})


def main() -> None:
    floor, depth = load()
    base = measure(floor, depth)
    cv2.imwrite(str(CAP / "break_base_mask.png"), base["opened"])
    if not ARGS or (ARGS[0] not in (*CASES, "all", "blind", "guess")):
        raise SystemExit("python 6_break_one.py all | " + " | ".join(CASES) + " | blind [시드 숫자] | guess <고장 이름>")
    print(f"기준(고장 없음): 개수 {base['count']}개, 높이(mm) {base['heights_mm'] or '-'}  (H_MIN={fo.H_MIN} mm, MIN_AREA={fo.MIN_AREA} px)")
    if ARGS[0] == "blind":
        if len(ARGS) > 1 and not ARGS[1].isdigit():
            raise SystemExit("시드는 0 이상의 정수로 쓴다. 예: python 6_break_one.py blind 7")
        seed = int(ARGS[1]) if len(ARGS) > 1 else int(time.time() * 1000) % 1_000_000  # 시드를 안 주면 지금 시각으로 정한다
        rng = np.random.default_rng(seed)
        case = list(CASES)[int(rng.integers(len(CASES)))]
        size = {}
        if case in BLIND_SIZE:
            name = BLIND_SIZE[case]
            low, high = BLIND_RANGES[name]
            size = {name: round(float(rng.uniform(low, high)), 3 if name == "HOLE_RATE" else 2)}
            globals().update(size)  # inject가 읽는 맨 위 상수를 이번 크기로 바꾼다
        (CAP / "blind_case.txt").write_text(json.dumps({"seed": seed, "case": case, "size": size}, ensure_ascii=False), encoding="utf-8")
        print(f"시드 {seed} (같은 시드로 python 6_break_one.py blind {seed}를 다시 실행하면 같은 고장이다)")
        run_case(case, floor, depth, base, seed=seed, quiet=True)
        return
    if ARGS[0] == "guess":
        path = CAP / "blind_case.txt"
        if not path.exists() or len(ARGS) < 2:
            raise SystemExit("python 6_break_one.py blind를 먼저 실행하고, python 6_break_one.py guess <고장 이름>으로 답을 쓴다.")
        if ARGS[1] not in CASES:
            raise SystemExit(f"{ARGS[1]}은(는) 고장 이름이 아니다. 다음 중 하나를 쓴다: " + ", ".join(CASES))
        answer = json.loads(path.read_text(encoding="utf-8"))
        verdict = "맞음" if ARGS[1] == answer["case"] else "틀림"
        sizes = ", ".join(f"{k} = {v:g}" for k, v in answer["size"].items()) or "크기 없음"
        (CAP / "blind_guess.txt").write_text(f"정답 {answer['case']}, 추측 {ARGS[1]}, {verdict}, 크기 {sizes}, 시드 {answer['seed']}\n", encoding="utf-8")
        print(f"{verdict}: 정답은 {answer['case']} ({CASES[answer['case']]})")
        print(f"크기: {sizes}, 시드 {answer['seed']}")
        return
    for case in CASES if ARGS[0] == "all" else [ARGS[0]]:
        run_case(case, floor, depth, base)
    print(f"\n저장: {LOG_PATH.as_posix()}, {CAP.as_posix()}/break_<이름>_mask.png")


if __name__ == "__main__":
    main()
