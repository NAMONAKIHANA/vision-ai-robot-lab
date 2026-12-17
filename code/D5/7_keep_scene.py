"""D5 실습 1 — 찍은 장면과 그 결과를 이름을 붙여 보관하고, 나중에 다시 꺼내 쓴다.

장면을 바꿔 찍으면 captures의 장면 파일이 덮어써진다. 보관해 두면 같은 장면으로 SCORE_MIN이나 model.pt만 바꿔 다시 실행할 수 있다.
실행: python 7_keep_scene.py save 이름     (captures의 장면 파일과, 그 장면을 찍은 뒤 만든 target.png, target_mask.png, target.json, objects.csv를 scenes/이름/에 복사한다)
      python 7_keep_scene.py load 이름     (scenes/이름/의 장면 파일을 captures로 되돌린다)
      python 7_keep_scene.py table         (scenes/의 장면마다 찾은 물체 수와 목표 물체 값을 표로 보고 scenes/summary.csv로 저장한다)
연습: 명령 끝에 sample을 붙인다 (python 7_keep_scene.py save 기준 sample). captures/sample의 연습 장면과 결과를 쓴다. 보관 폴더는 같다.
"""

import csv
import json
import shutil
import sys
from pathlib import Path

SCENES = Path("scenes")
SCENE_FILES = ("scene_color.png", "scene_depth.tiff")


def where(practice: bool) -> tuple[Path, Path]:
    """(장면 파일과 target.png가 있는 폴더, target.json과 objects.csv가 있는 폴더)."""
    cap = Path("captures/sample") if practice else Path("captures")
    return cap, (cap if practice else Path("."))


def save(name: str, practice: bool) -> None:
    cap, out = where(practice)
    missing = [f for f in SCENE_FILES if not (cap / f).exists()]
    if missing:
        raise SystemExit(f"{cap.as_posix()}에 {', '.join(missing)}가 없습니다. 1_capture_scene.py를 먼저 실행하세요.")
    dest = SCENES / name
    dest.mkdir(parents=True, exist_ok=True)
    scene_time = max((cap / f).stat().st_mtime for f in SCENE_FILES)
    for src in [cap / f for f in (*SCENE_FILES, "target.png", "target_mask.png")] + [out / f for f in ("target.json", "objects.csv")]:
        if src.exists() and (src.name in SCENE_FILES or src.stat().st_mtime >= scene_time):
            shutil.copy2(src, dest / src.name)
        else:
            (dest / src.name).unlink(missing_ok=True)  # 이번 장면으로 만든 결과가 아닌 파일(목표를 못 찾아 target.json이 없음, 장면을 바꾼 뒤 2_pick_target.py를 안 돌림 등)이 보관본에 남지 않게
    print(f"보관: {dest.as_posix()}  ({', '.join(sorted(p.name for p in dest.iterdir()))})")


def load(name: str, practice: bool) -> None:
    cap, _ = where(practice)
    src = SCENES / name
    if not (src / SCENE_FILES[0]).exists():
        raise SystemExit(f"{src.as_posix()}가 없습니다. 보관한 장면: {[p.name for p in sorted(SCENES.glob('*')) if p.is_dir()]}")
    cap.mkdir(parents=True, exist_ok=True)
    for f in SCENE_FILES:
        shutil.copy(src / f, cap / f)  # 수정 시각을 지금으로 해야 이 장면 뒤에 만든 결과만 save가 같이 보관한다
    print(f"{src.as_posix()}의 장면을 {cap.as_posix()}로 되돌렸습니다. 이제 python 2_pick_target.py{' sample' if practice else ''}를 실행하세요.")


def table() -> None:
    rows = []
    for d in sorted(p for p in SCENES.glob("*") if p.is_dir()):
        objects = list(csv.DictReader((d / "objects.csv").open(encoding="utf-8"))) if (d / "objects.csv").exists() else []
        target = json.loads((d / "target.json").read_text(encoding="utf-8")) if (d / "target.json").exists() else None
        rows.append([d.name, len(objects)] + ([target["score"], target["u"], target["v"], target["z_mm"]] if target else ["", "", "", ""]))
    if not rows:
        raise SystemExit("scenes/에 보관한 장면이 없습니다. python 7_keep_scene.py save 이름")
    print("장면          물체 수  목표 점수       u       v   Z(mm)")
    for name, n, *t in rows:
        print(f"{name:10s} {n:8d}  " + ("목표 값 없음" if t[0] == "" else f"{t[0]:8.2f} {t[1]:7.1f} {t[2]:7.1f} {t[3]:7.1f}"))
    with (SCENES / "summary.csv").open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["scene", "found", "score", "u", "v", "z_mm"])
        w.writerows(rows)
    print("저장:", (SCENES / "summary.csv").as_posix())


def main() -> None:
    args = [a for a in sys.argv[1:] if a != "sample"]
    practice = "sample" in sys.argv[1:]
    if args == ["table"]:
        table()
    elif len(args) == 2 and args[0] in ("save", "load"):
        (save if args[0] == "save" else load)(args[1], practice)
    else:
        raise SystemExit("사용법: python 7_keep_scene.py save 이름 | load 이름 | table   (연습이면 끝에 sample)")


if __name__ == "__main__":
    main()
