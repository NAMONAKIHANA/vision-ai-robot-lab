"""D2 7_scene_runs — 지금 captures에 있는 장면(1_capture_pair.py로 찍은 것)에서 물체를 찾아, 실물 측정 한 줄을 scene_runs.csv에 남긴다.

실행: python 7_scene_runs.py gap10 2   (과제 이름, 작업대에 실제로 놓은 물체 개수. 자로 잰 높이가 있으면 --ref 55를 덧붙인다)
연습: 명령 끝에 sample을 붙이면 captures/sample/scenes의 과제별 연습 장면(0_make_sample.py가 만든다)으로 같은 일을 한다. 연습 장면에 놓인 개수는 과제마다 다르다(gap0 2, gap10 2, gap15 2, gap20 2, sheet_thin 2, sheet_thick 2, shine 2, stack 2, shadow 2, stand 1, many 5).
과제 이름: gap0 gap10 gap15 gap20 sheet_thin sheet_thick shine stack shadow stand many (아래 TASKS)
결과: 터미널에 찾은 물체 표와 놓은 개수와의 비교, 같은 장면을 D3 방식(../D3/find_objects.py, 가까운 조각을 묶는다)으로 센 개수, captures/scene_<과제>.png, captures/scene_runs.csv(과제마다 한 줄, 다시 하면 그 줄을 바꾼다)
- 두 번째 인자는 놓은 개수다. 예상이 아니라 작업대에 놓은 물체를 센 사실이고, 찾은 개수와 견주는 기준이다.
- 물체는 3_find_objects.py의 find_objects로 찾는다. H_MIN, MIN_AREA는 그 파일의 우리 조 값이다.
- D3 방식 개수는 ../D3/find_objects.py를 파일 경로로 읽어 센다. 그 파일이 없으면 안내만 출력하고 나머지는 그대로 한다.
- --ref는 자로 잰 가장 높은 곳의 높이(mm)다. 이 값이 있는 줄은 5_mm_error.py가 「참고: 실물 측정」 표에 넣는다(평균·최대에는 넣지 않는다).
"""

import csv
import importlib
import importlib.util
import sys
from pathlib import Path

import cv2
import numpy as np

fo = importlib.import_module("3_find_objects")  # 파일 이름이 숫자로 시작해 import 문으로는 읽지 못한다
TASKS = {
    "gap0": "물체 두 개를 간격 0 mm로 맞닿게 놓는다 (바닥은 그대로)",
    "gap10": "두 물체 사이에 10 mm 틈을 둔다 (종이나 자 눈금으로 잰다)",
    "gap15": "두 물체 사이에 15 mm 틈을 둔다",
    "gap20": "두 물체 사이에 20 mm 틈을 둔다",
    "sheet_thin": "바닥을 찍은 뒤 작업대에 얇은 판(약 3 mm)을 깔고 물체를 올려 장면만 다시 찍는다",
    "sheet_thick": "바닥을 찍은 뒤 작업대에 H_MIN보다 두꺼운 판을 깔고 물체를 올려 장면만 다시 찍는다",
    "shine": "반짝이는 물체(금속, 유광)에 손전등이나 스마트폰 조명을 직접 비추며 장면만 다시 찍는다",
    "stack": "물체 하나 위에 다른 물체를 올린다 (--ref: 쌓은 전체 높이를 자로 잰 값)",
    "shadow": "높은 물체 바로 옆(5 mm 안)에 낮은 물체를 놓는다",
    "stand": "물체 하나를 세워 놓는다 (--ref: 세운 높이를 자로 잰 값)",
    "many": "물체를 PLACED_COUNT보다 2개 더 놓는다. 서로 떨어뜨려 작업대에 빽빽하게",
}
FIELDS = ["task", "expected", "count", "match", "h_min_mm", "min_area_px", "heights_mm", "areas_px", "valid_pct", "ref_mm", "d3_count", "d3_gap_mm"]
# expected = 놓은 개수(사실), match = 놓은 개수와 찾은 개수가 같으면 같음, 아니면 다름


def d3_module():
    """../D3/find_objects.py를 파일 경로로 읽는다. 이 파일이 code/D2에 있든 code/D2/정답에 있든 code/D3를 찾는다. 못 읽으면 None."""
    here = Path(__file__).resolve().parent
    for root in (here.parent, here.parent.parent):
        path = root / "D3" / "find_objects.py"
        if path.exists():
            spec = importlib.util.spec_from_file_location("d3_find_objects", path)
            module = importlib.util.module_from_spec(spec)
            spec.loader.exec_module(module)
            return module
    return None


def d3_count(floor: np.ndarray, depth: np.ndarray) -> tuple[int | None, float | None]:
    """D3 방식(가까운 조각 묶기)으로 센 개수와 묶는 간격(mm). 못 읽으면 (None, None)이다."""
    try:
        module = d3_module()
        if module is None:
            raise FileNotFoundError("../D3/find_objects.py가 없다")
        return len(module.find_objects(floor, depth)[0]), float(module.GROUP_GAP_MM)
    except (OSError, ImportError, SyntaxError, AttributeError, KeyError) as e:  # D3 파일이 없거나 고쳐 쓰다 깨진 경우에도 D2 결과는 남긴다
        print(f"D3 방식 개수는 건너뛴다 (../D3/find_objects.py를 못 읽음: {type(e).__name__}: {e}). D3 폴더가 code/D2와 나란히 있는지 본다.")
        return None, None


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "sample"]
    practice = len(args) < len(sys.argv) - 1
    ref = None
    if "--ref" in args:
        i = args.index("--ref")
        try:
            ref = float(args[i + 1])
        except (IndexError, ValueError):  # --ref 뒤에 값이 없거나 숫자가 아니면 아래에서 사용법을 출력한다
            ref = None
        args = args[:i] + args[i + 2:]
    if len(args) != 2 or args[0] not in TASKS or not args[1].isdigit() or ("--ref" in sys.argv and ref is None):
        raise SystemExit("python 7_scene_runs.py <과제 이름> <놓은 개수> [--ref 높이mm] [sample]\n" + "\n".join(f"  {k}: {v}" for k, v in TASKS.items()))
    task, placed = args[0], int(args[1])
    cap = Path("captures/sample") if practice else Path("captures")
    scene_dir = cap / "scenes" if practice and (cap / "scenes" / f"{task}_depth.tiff").exists() else None  # 연습은 과제별 장면이 있으면 그것을 쓴다
    if practice and scene_dir is None:
        print(f"{task}의 연습 장면이 없어 기본 연습 장면(scene_depth.tiff)을 쓴다. python 0_make_sample.py를 다시 실행하면 만들어진다.")
    paths = [cap / "floor_depth.tiff",
             scene_dir / f"{task}_depth.tiff" if scene_dir else cap / "scene_depth.tiff",
             scene_dir / f"{task}_color.png" if scene_dir else cap / "scene_color.png"]
    missing = [p for p in paths if not p.exists()]
    if missing:
        raise SystemExit(f"{', '.join(p.as_posix() for p in missing)}가 없습니다. 1_capture_pair.py로 찍거나(연습은 python 0_make_sample.py) 터미널이 code/D2 폴더인지 확인하세요.")
    floor, depth, color = (cv2.imread(str(p), cv2.IMREAD_UNCHANGED if p.suffix == ".tiff" else cv2.IMREAD_COLOR) for p in paths)
    objects, _ = fo.find_objects(floor, depth)
    valid = np.isfinite(depth) & (depth > 0) & (floor > 0)
    print(f"[{task}] {TASKS[task]}")
    print(f"찾은 물체: {len(objects)}개  (H_MIN={fo.H_MIN} mm, MIN_AREA={fo.MIN_AREA} px)")
    print(" #      u      v  높이(mm)  면적(px)")
    for i, o in enumerate(objects):
        print(f"{i:2d} {o['u']:6.1f} {o['v']:6.1f} {o['height']:9.1f} {o['area']:9.0f}")
    same = len(objects) == placed
    print(f"놓은 {placed}개 → 찾은 {len(objects)}개: {'같음' if same else '다름 (덩어리가 어떻게 합쳐지거나 나뉘었는지 마스크 그림에서 본다)'}")
    d3_n, d3_gap = d3_count(floor, depth)
    if d3_n is not None:
        print(f"D3 방식(가장자리 간격 {d3_gap:g} mm 안의 조각은 한 물체로 묶는다): {d3_n}개 ({'놓은 개수와 같음' if d3_n == placed else '놓은 개수와 다름'})")
    if ref is not None and objects:
        top = max(o["height"] for o in objects)
        print(f"가장 높은 물체 {top:.1f} mm, 자 {ref:.1f} mm, 오차 {top - ref:+.1f} mm")
    cv2.imwrite(str(cap / f"scene_{task}.png"), fo.draw(color, objects))
    row = {"task": task, "expected": placed, "count": len(objects), "match": "같음" if same else "다름", "h_min_mm": fo.H_MIN,
           "min_area_px": fo.MIN_AREA, "heights_mm": " ".join(f"{o['height']:.1f}" for o in objects),
           "areas_px": " ".join(f"{o['area']:.0f}" for o in objects), "valid_pct": round(100 * float(valid.mean()), 1),
           "ref_mm": "" if ref is None else ref, "d3_count": "" if d3_n is None else d3_n, "d3_gap_mm": "" if d3_gap is None else d3_gap}
    log = cap / "scene_runs.csv"
    rows = []
    if log.exists():
        with log.open(newline="", encoding="utf-8") as f:
            rows = [r for r in csv.DictReader(f) if r["task"] != task]
    rows.append(row)
    with log.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)
    print(f"저장: {cap.as_posix()}/scene_{task}.png, {log.as_posix()}")


if __name__ == "__main__":
    main()
