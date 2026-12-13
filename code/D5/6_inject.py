"""D5 실습 5 — 일부러 장면을 망가뜨려 1단계(검출 → 목표 고르기 → 값)가 어디서 멈추는지 본다.

기준 장면(아무것도 안 건드림)을 먼저 기록하고, 가림 · 조명 · 모르는 물체를 하나씩 더해 같은 자리의 목표 물체를 다시 찍는다.
한 번에 하나만 바꾼다. 조 설정(model.pt, TARGET, SCORE_MIN)은 실습 5에서 정한 값 그대로 둔다.
실행: python 6_inject.py 이름   (장면을 망가뜨리고 1_capture_scene.py로 찍은 뒤. 이름은 아래 여섯 가지를 쓴다)
      기준 · 가림_절반 · 가림_대부분 · 어둡게 · 밝게 · 모르는물체
      같은 일을 설정만 바꿔 다시 할 때는 이름 뒤에 @설명을 붙인다 (예: python 6_inject.py 어둡게@SCORE_MIN0.3). 뜻은 @ 앞의 이름이 정한다
연습: python 6_inject.py sample 이름   (카메라 없이. captures/sample의 연습 장면에 같은 일을 컴퓨터로 가한다. 결과도 captures/sample 폴더에 쓴다)
필요: model.pt. 기준 이름은 반드시 가장 먼저 실행한다(다른 이름은 기준 줄과 비교한다)
결과: 화면에 한 줄 요약, inject.csv(이름마다 한 줄, 같은 이름은 덮어쓴다. 제출 파일), captures/inject_번호.png(번호는 inject.csv의 줄 번호. OpenCV가 한글 파일 이름을 못 써서 번호로 저장한다)
연습의 모사: 가림은 목표 물체 위에 회색 조각을 덮고 그 칸 depth를 3 mm 가깝게(종이 한 장 두께) 바꾼다. 어둡게·밝게는 컬러만 바꾸고 depth는 그대로다. 모르는 물체는 어느 클래스와도 다른 색 타원을 빈 곳에 놓는다.
실제 장면에서는 가림 = 종이를 목표 물체 위에 올려 덮기(손으로 들어 올리면 카메라 최소 작업 거리 300 mm 안이라 depth가 비므로 올려 둔다), 어둡게 = 실습실 조명 끄기, 밝게 = 스마트폰 손전등을 작업대에 비추기, 모르는 물체 = 클래스에 없는 물건 놓기다.
조명을 바꾸면 컬러뿐 아니라 depth도 바뀔 수 있어(반짝이는 면은 depth가 빔) 화면 끝에 장면 depth 빈 픽셀 비율을 같이 찍는다. 연습은 컬러만 바꾸므로 비율이 그대로다.
"""

import csv
import importlib
import math
import sys

import cv2
import numpy as np

from detector import detect, device, load_model

pick = importlib.import_module("2_pick_target")  # 파일 이름이 숫자로 시작해 import 문으로는 못 가져온다. python 6_inject.py sample 이름이면 captures/sample

INJECT_PATH = pick.OUT_DIR / "inject.csv"
FIELDS = ["case", "found", "target_found", "class", "score", "u", "v", "z_mm", "stage", "image", "nan_pct"]
MOVE_PX = 20.0  # 기준에서 이만큼(px)보다 멀리 옮겨 갔으면 어긋난 것
Z_LIMIT = 20.0  # 기준과 Z가 이만큼(mm)보다 다르면 어긋난 것


def find_all(color: np.ndarray, depth: np.ndarray, model, dev) -> list[dict]:
    """2_pick_target.py main()과 같은 방식으로 장면의 모든 물체를 (u, v, Z, 각도)와 함께 구한다."""
    objects = []
    for mask, label, score in zip(*detect(model, color, dev)):
        o = pick.measure(mask, depth)
        if o is not None:
            o["label"], o["score"] = int(label), float(score)
            objects.append(o)
    return objects


def stage(found: int, target: dict | None, base: dict) -> str:
    """found: 찾은 물체 수, target: 목표 물체, base: 기준 장면의 목표 물체({u, v, z})."""
    if found == 0:
        return "검출에서 멈춤"
    if target is None:
        return "목표 고르기에서 멈춤"
    # TODO(빈칸): 목표 물체가 기준에서 MOVE_PX보다 멀리 갔거나(math.hypot(u 차이, v 차이)) Z가 Z_LIMIT보다 많이 다르면 True인 식을 쓴다. or로 잇는다. t11과 같은 줄이다.
    # 사용법: math.hypot(a, b)는 √(a² + b²)를 돌려준다. 예: math.hypot(3, 4)는 5.0. 조건 둘을 `A or B`로 이으면 하나라도 True일 때 True다.
    moved = ____
    return "값이 어긋남" if moved else "통과"


def cover(color: np.ndarray, depth: np.ndarray, base: dict, part: float) -> None:
    """목표 물체를 감싼 사각형의 왼쪽 part만큼을 회색 조각으로 덮는다. 조각은 물체 윗면에 놓인 종이라 3 mm만 카메라에 가깝다."""
    x, y, w, h = cv2.boundingRect(cv2.boxPoints(base["rect"]).astype(np.int32))
    x2 = x + int(w * part)
    color[y:y + h, x:x2] = 120
    depth[y:y + h, x:x2] = base["z"] - 3


def add_unknown(color: np.ndarray, depth: np.ndarray, objects: list[dict]) -> None:
    """물체에서 가장 먼 빈 곳에 어느 클래스와도 다른 색 타원(높이 40 mm)을 놓는다."""
    h, w = depth.shape
    spots = [(x, y) for x in range(150, w - 150, 50) for y in range(100, h - 100, 50)]
    far = max(spots, key=lambda p: min(math.hypot(p[0] - o["u"], p[1] - o["v"]) for o in objects))
    region = np.zeros((h, w), np.uint8)
    cv2.ellipse(region, far, (90, 55), 30, 0, 360, 1, -1)
    ok = np.isfinite(depth) & (depth > 0)
    color[region > 0] = (200, 60, 200)
    depth[region > 0] = float(np.median(depth[ok])) - 40


EFFECTS = {  # 연습에서 가하는 일. (color, depth, 원래 장면의 물체들, 원래 장면의 목표 물체) → None. 제자리에서 바꾼다
    "기준": lambda c, d, objs, base: None,
    "가림_절반": lambda c, d, objs, base: cover(c, d, base, 0.5),
    "가림_대부분": lambda c, d, objs, base: cover(c, d, base, 0.9),
    "어둡게": lambda c, d, objs, base: np.copyto(c, (c * 0.25).astype(np.uint8)),
    "밝게": lambda c, d, objs, base: np.copyto(c, np.clip(c.astype(np.float32) * 2.2, 0, 255).astype(np.uint8)),
    "모르는물체": lambda c, d, objs, base: add_unknown(c, d, objs),
}


def read_rows() -> dict[str, dict]:
    if not INJECT_PATH.exists():
        return {}
    with INJECT_PATH.open(encoding="utf-8") as f:
        return {r["case"]: r for r in csv.DictReader(f)}


def main() -> None:
    names = [a for a in sys.argv[1:] if a != "sample"]
    if len(names) != 1:
        raise SystemExit(f"사용법: python 6_inject.py {'sample ' if pick.PRACTICE else ''}이름   이름: {' · '.join(EFFECTS)}")
    case = names[0]
    kind = case.split("@")[0]  # @ 뒤는 설명이라 연습에서 가하는 일을 정하지 않는다
    if pick.PRACTICE and kind not in EFFECTS:
        raise SystemExit(f"연습 이름은 {' · '.join(EFFECTS)} 중 하나입니다(뒤에 @설명을 붙일 수 있다).")
    color = cv2.imread(str(pick.COLOR_PATH))
    depth = cv2.imread(str(pick.DEPTH_PATH), cv2.IMREAD_UNCHANGED)
    if color is None or depth is None:
        raise SystemExit(f"{pick.CAP.as_posix()} 폴더에 장면이 없습니다. 1_capture_scene.py(연습이면 0_make_sample.py)를 먼저 실행하세요.")
    dev = device()
    model, classes = load_model(dev)
    if pick.TARGET not in classes:
        raise SystemExit(f"TARGET = {pick.TARGET}이 model.pt의 클래스에 없습니다. 클래스: {classes}")

    if pick.PRACTICE and kind != "기준":  # 원래 장면에서 목표 물체의 자리를 알아야 그 위를 가릴 수 있다
        objects0 = find_all(color, depth, model, dev)
        base0 = pick.choose(objects0)
        if base0 is None:
            raise SystemExit("연습 장면에서 목표 물체를 못 찾았습니다. 기준 장면부터 확인하세요.")
        EFFECTS[kind](color, depth, objects0, base0)
    objects = find_all(color, depth, model, dev)
    target = pick.choose(objects)

    rows = read_rows()
    if case == "기준":
        if target is None:
            raise SystemExit("기준 장면에서 목표 물체를 못 찾았습니다. 기준은 목표 물체가 잘 보이는 장면이어야 합니다.")
        base = {"u": target["u"], "v": target["v"], "z": target["z"]}
    elif "기준" not in rows or not rows["기준"]["u"]:
        raise SystemExit("inject.csv에 기준 줄이 없습니다. 아무것도 건드리지 않은 장면으로 python 6_inject.py 기준을 먼저 실행하세요.")
    else:
        base = {"u": float(rows["기준"]["u"]), "v": float(rows["기준"]["v"]), "z": float(rows["기준"]["z_mm"])}

    result = stage(len(objects), target, base)
    nan_pct = round(100 * float(1 - ((depth > 0) & np.isfinite(depth)).mean()), 2)  # 장면 depth에서 값이 없는 픽셀 비율. 조명이 depth를 바꾸는지 본다
    row = {"case": case, "found": len(objects), "target_found": int(target is not None), "class": "", "score": "", "u": "", "v": "", "z_mm": "", "stage": result, "image": "", "nan_pct": nan_pct}
    if target is not None:
        row.update({"class": target["label"], "score": round(target["score"], 2), "u": round(target["u"], 1), "v": round(target["v"], 1), "z_mm": round(target["z"], 1)})
    rows[case] = row
    image = pick.CAP / f"inject_{list(rows).index(case) + 1}.png"  # OpenCV는 한글이 든 파일 이름으로 저장하지 못한다
    row["image"] = image.as_posix()
    with INJECT_PATH.open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=FIELDS)
        w.writeheader()
        w.writerows(rows.values())

    cv2.imwrite(str(image), pick.draw(color, objects, target))
    where = "목표 물체 없음" if target is None else f"목표 u {row['u']}  v {row['v']}  Z {row['z_mm']} mm  점수 {row['score']}"
    print(f"{case}: 찾은 물체 {len(objects)}개  {where}  장면 depth 빈 픽셀 {row['nan_pct']} %")
    if target is not None and case != "기준":
        print(f"  기준과의 차이  Δu {row['u'] - base['u']:+.1f} px  Δv {row['v'] - base['v']:+.1f} px  ΔZ {row['z_mm'] - base['z']:+.1f} mm")
    print(f"  결과: {result}")
    print("저장:", image.as_posix())
    print("저장:", INJECT_PATH.as_posix())


if __name__ == "__main__":
    main()
