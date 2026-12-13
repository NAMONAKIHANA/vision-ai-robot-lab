"""D4 실습 — 기준(results)과 exp 폴더의 실험을 한 표로 놓고, 기준과 달라진 정도를 본다.

실행: python 6_compare.py   (code/D4 폴더에서. 4_experiment.py로 만든 exp/이름/result.json을 읽는다)
연습: 명령 끝에 sample
화면: 실험마다 조건, 학습용·검증용 사진 수, 네 수, 정밀도, 재현율, 기준과의 재현율 차이.
결과: compare.txt
기준 줄은 실습 4에서 만든 results(실습 5에서 이름을 바꿨으면 results_0.5)의 summary.txt다.
검증용 사진이 실험마다 다를 수 있다(split=leak은 검증용 사진 자체가 다르다). 사진 수가 다르면 점수를 그대로 빼지 않고 줄을 보고 판단한다.
"""

import json
import re
from pathlib import Path

from photo_dataset import WORK_DIR, load_split


def read_summary(folder: Path) -> dict | None:
    path = folder / "summary.txt"
    if not path.exists():
        return None
    text = path.read_text(encoding="utf-8")
    counts = re.search(r"정검출 (\d+), 오분류 (\d+), 미검출 (\d+), 오검출 (\d+)", text)
    photos = re.search(r"검증용 사진 (\d+)장", text)
    if not counts or not photos:
        return None
    correct, confused, missed, false = (int(x) for x in counts.groups())
    return {"correct": correct, "confused": confused, "missed": missed, "false": false, "val_photos": int(photos[1])}


def rates(s: dict) -> tuple[float | None, float | None]:
    """(정밀도, 재현율). 분모가 0이면 None."""
    n_pred = s["correct"] + s["confused"] + s["false"]
    truth = s["correct"] + s["confused"] + s["missed"]
    return (s["correct"] / n_pred if n_pred else None), (s["correct"] / truth if truth else None)


def show(x: float | None) -> str:
    return "—" if x is None else f"{x:.2f}"


def condition(options: dict) -> str:
    return " ".join(k if v is True else f"{k}={v}" for k, v in options.items()) or "기준과 같은 조건"


def main() -> None:
    base = read_summary(WORK_DIR / "results") or read_summary(WORK_DIR / "results_0.5")
    if base is None:
        raise SystemExit("기준 결과(results/summary.txt)가 없습니다. 3_evaluate.py를 먼저 실행하세요.")
    entries = [("기준", "results", base, len(load_split()["train"]))]
    for path in sorted((WORK_DIR / "exp").glob("*/result.json")):
        info = json.loads(path.read_text(encoding="utf-8"))
        summary = read_summary(path.parent) or {k: info[k] for k in ("correct", "confused", "missed", "false", "val_photos")}
        entries.append((info["name"], condition(info["options"]), summary, info["train_photos"]))
    base_recall = rates(base)[1]
    lines = ["이름\t조건\t학습\t검증\t정검출\t오분류\t미검출\t오검출\t정밀도\t재현율\t기준 대비 재현율"]
    for name, cond, s, train in entries:
        precision, recall = rates(s)
        diff = "" if recall is None or base_recall is None or name == "기준" else f"{recall - base_recall:+.2f}"
        lines.append(f"{name}\t{cond}\t{train or '—'}\t{s['val_photos']}\t{s['correct']}\t{s['confused']}\t{s['missed']}\t{s['false']}\t{show(precision)}\t{show(recall)}\t{diff}")
    text = "\n".join(lines)
    print(text)
    (WORK_DIR / "compare.txt").write_text(text + "\n", encoding="utf-8")
    if len(entries) == 1:
        print("exp 폴더에 실험이 아직 없습니다. python 4_experiment.py 이름 조건 으로 만드세요.")


if __name__ == "__main__":
    main()
