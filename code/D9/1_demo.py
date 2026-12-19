"""D9 실습 1, 3 — 연속 시연. ../D8/2_run_all.py를 DEMO_RUNS번 이어서 실행하고, 회마다 demo_log.csv에 한 줄을 남긴다.

실행: python 1_demo.py              연습. 장면 5번부터 DEMO_RUNS개 (D8에서 쓰지 않은 배치. 회마다 물체 자리가 다르다)
      python 1_demo.py real         실제 카메라와 로봇 HCR-3A (강사와 함께, 비상정지 버튼 옆에 한 사람)
      python 1_demo.py sort         연습 정렬 변형. SORT_RUNS회, 클래스마다 놓을 곳이 다르다 (D7 place.json의 by_class)
      python 1_demo.py real sort    실제 장비 정렬 변형
연속 시연 규칙
- 회 사이에는 물체 자리만 바꾼다. 코드와 설정 파일은 고치지 않는다
- 로봇은 매 회 홈 포즈로 돌아와 다음 회를 홈 포즈에서 촬영한다. 회 사이에 로봇 자세는 건드리지 않는다
- 한 회가 멈춰도 다음 회로 간다. 멈춘 단계와 이유는 기록에 남는다
- 완주는 2_run_all.py 결과가 「완주」인 회만 센다 (DO 켜고 끄는 순서는 D8에서 펜던트로 확인했다)
- 정렬 변형: 회마다 D5 2_pick_target.py의 TARGET(설정 값 한 줄)을 앞 회와 다른 클래스 번호로 바꾼다. 클래스마다 놓을 곳이 다르다 (D8 4단계가 place.json의 by_class로 고른다)
결과: demo_log.csv  시연(시작 시각), 회, 2_run_all.py가 ../D8/run_log.csv에 더한 줄, 변형, 물체 이름·베이스 X, Y(완주한 회만. D6 오프셋을 더한, 로봇이 가려던 자리), 놓을 곳(정렬 변형만)
필요: ../D8의 2_run_all.py, 그리고 D8이 읽는 ../D5, ../D6, ../D7 (빈칸을 채운 D5 2_pick_target.py, D6 2_to_base.py, D7 2_move_path.py)
"""

import csv
import json
import math
import subprocess
import sys
import tokenize
from datetime import datetime
from pathlib import Path

DEMO_RUNS = 5  # 연속 시연 횟수. 강사가 바꾸라고 하면 이 값을 바꾼다
SORT_RUNS = 2  # 정렬 변형 횟수. 놓을 곳 2곳에 클래스 2개를 한 번씩
FIRST_SCENE = 5  # 연습 장면 시작 번호. D8 실습 2에서 0~4번을 썼다
D8_DIR = Path("../D8")
RUN_LOG = D8_DIR / "run_log.csv"
PICK_LOG = D8_DIR / "captures/pick_place_log.csv"  # D8 4단계가 실행마다 물체·놓을 곳 자리를 더하는 파일
PLACE_PATH = Path("../D7/place.json")
SAME_SPOT_MM = 50.0  # D7 2_move_path.py의 SAME_SPOT_MM과 같은 값. 놓을 곳끼리 이보다 가까우면 같은 자리로 본다
DEMO_LOG = Path("demo_log.csv")
EXTRA_COLUMNS = ["변형", "물체", "물체_X_mm", "물체_Y_mm", "놓을 곳"]  # run_log.csv 열 9개 뒤에 붙는다


def read_rows(path: Path) -> list[list[str]]:
    if not path.exists():
        return []
    with path.open(encoding="utf-8-sig", newline="") as f:
        return list(csv.reader(f))


def check_d8() -> None:
    """D8의 2_run_all.py가 없거나 D5 2_pick_target.py, D6 2_to_base.py, D7 2_move_path.py에 빈칸이 남았으면 시연 전에 멈춘다. 시연 중에 같은 이유로 N번 멈추지 않게 한다."""
    if not (D8_DIR / "2_run_all.py").exists():
        raise SystemExit("../D8/2_run_all.py가 없습니다. code/D9를 code/D8 옆에 두세요.")
    for rel in ("../D5/2_pick_target.py", "../D6/2_to_base.py", "../D7/2_move_path.py"):  # D8 2~4단계가 이 세 파일을 실행한다
        if not Path(rel).exists():
            raise SystemExit(f"{rel}가 없습니다. code/D9를 code/D5~D8 옆에 두세요.")
        with Path(rel).open("rb") as f:  # 문자열·주석 안의 ____는 빈칸이 아니다. 코드 이름으로 쓴 것만 센다
            names = [t.string for t in tokenize.tokenize(f.readline) if t.type == tokenize.NAME]
        if "____" in names:
            raise SystemExit(f"{rel}에 빈칸(____)이 남아 있습니다. 해당 날의 빈칸을 먼저 채우세요. (code/D9에서 실행 중이면 그 파일을 열어 ____를 찾는다)")


def read_place() -> dict:
    if not PLACE_PATH.exists():
        raise SystemExit("../D7/place.json이 없습니다. 연습이면 D7 폴더에서 python 0_make_sample.py, 실제 장비면 1_save_place.py를 먼저 실행하세요.")
    return json.loads(PLACE_PATH.read_text(encoding="utf-8"))


def check_sort(place: dict) -> None:
    """정렬 변형은 놓을 곳이 클래스마다 달라야 한다. place.json의 by_class에 2곳 이상, 서로 SAME_SPOT_MM 이상 떨어져 있어야 한다."""
    spots = place.get("by_class") or {}
    if len(spots) < 2:
        raise SystemExit("../D7/place.json에 by_class(클래스 이름별 놓을 곳)가 2곳 이상 있어야 정렬 변형을 합니다. D7에서 python 1_save_place.py class로 클래스마다 저장한 place.json이어야 합니다.")
    names = list(spots)
    for i, a in enumerate(names):
        for b in names[i + 1 :]:
            gap = math.dist((spots[a]["x_mm"], spots[a]["y_mm"]), (spots[b]["x_mm"], spots[b]["y_mm"]))
            if gap < SAME_SPOT_MM:
                raise SystemExit(f"놓을 곳 {a}와 {b}가 {gap:.0f} mm 떨어져 있습니다. {SAME_SPOT_MM:.0f} mm 이상 떨어뜨려야 합니다.")


def snapshot(result: str, variant: str) -> list[str]:
    """완주한 회의 물체 이름, 로봇이 가려던 물체 X, Y(D6 오프셋을 더한 값), 정렬 변형의 놓을 곳을 EXTRA_COLUMNS 모양으로 돌려준다. 완주하지 못한 회는 비운다."""
    rows = read_rows(PICK_LOG)
    if result != "완주" or len(rows) < 2:
        return [variant, "", "", "", ""]
    last = dict(zip(rows[0], rows[-1], strict=False))  # D8 4단계가 완주한 회마다 더한 마지막 줄
    if "object_name" not in last:
        raise SystemExit("../D8/captures/pick_place_log.csv에 object_name 열이 없습니다. 강사에게 D8 최신 1_pick_place.py를 받으세요.")
    spot = f"({float(last['place_x_mm']):.1f}, {float(last['place_y_mm']):.1f})" if variant == "정렬" else ""
    return [variant, last["object_name"], f"{float(last['object_x_mm']):.1f}", f"{float(last['object_y_mm']):.1f}", spot]


def run_once(real: bool, scene: int) -> list[str]:
    """2_run_all.py를 한 번 실행하고, 그 실행이 run_log.csv에 더한 줄을 돌려준다."""
    before = len(read_rows(RUN_LOG))
    subprocess.run([sys.executable, "2_run_all.py", "real" if real else str(scene)], check=False, cwd=D8_DIR)
    rows = read_rows(RUN_LOG)
    if len(rows) <= max(before, 1):  # 처음이면 열 이름 줄과 함께 2줄이 생긴다
        raise SystemExit("2_run_all.py가 run_log.csv에 기록을 남기지 않았습니다. 바로 위 오류를 강사에게 보여 주세요.")
    return rows[-1]


def write_demo(header: list[str], row: list[str], extra: list[str]) -> None:
    new = not DEMO_LOG.exists()
    with DEMO_LOG.open("a", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if new:
            w.writerow(["시연", "회", *header, *EXTRA_COLUMNS])
        w.writerow([*row, *extra])


def main() -> None:
    arg = sys.argv[1:]
    if arg not in ([], ["real"], ["sort"], ["real", "sort"]):
        raise SystemExit("python 1_demo.py (연습), python 1_demo.py real (실제 장비), 뒤에 sort를 붙이면 정렬 변형입니다.")
    real = "real" in arg
    sort = "sort" in arg
    variant = "정렬" if sort else "기본"
    runs = SORT_RUNS if sort else DEMO_RUNS
    check_d8()
    place = {}
    if sort:
        place = read_place()
        check_sort(place)
    demo = datetime.now().strftime("%Y-%m-%d %H:%M")
    print(f"연속 시연 {demo}  {'실제 장비' if real else '연습'} {variant} {runs}회. 회 사이에는 물체 자리만 바꿉니다.")
    if sort:
        print("정렬 변형: 회마다 D5 2_pick_target.py의 TARGET을 앞 회와 다른 클래스 번호로 바꾼다. 클래스 이름별 놓을 곳: " + ", ".join(place["by_class"]))

    results, spots = [], []
    for k in range(1, runs + 1):
        scene = FIRST_SCENE + k - 1
        print(f"\n===== {k}/{runs}회 =====", flush=True)
        if real:
            input("물체 자리를 바꾸세요" + (". 그리고 D5 2_pick_target.py의 TARGET도 앞 회와 다른 클래스 번호로 바꾸세요" if sort else "") + ". 앞 회가 4단계를 완주했거나 강사가 로봇을 홈 포즈로 돌려놓았으면 Enter ")
        elif sort:
            input("D5 2_pick_target.py의 TARGET을 앞 회와 다른 클래스 번호로 바꾼 뒤 Enter ")
        row = run_once(real, scene)
        extra = snapshot(row[3], variant)
        write_demo(read_rows(RUN_LOG)[0], [demo, str(k), *row], extra)
        results.append(row[3])
        spots.append(extra[1:])

    print(f"\n연속 시연 {demo} 끝")
    for k, (result, (name, x, y, goal)) in enumerate(zip(results, spots, strict=True), 1):
        detail = f"  물체 {name} 베이스 X {x} Y {y} mm" if name else ""
        print(f"  {k}회  {result}{detail}" + (f" → 놓을 곳 {goal}" if goal else ""))
    print(f"완주 {results.count('완주')}/{runs}  기록: {DEMO_LOG.as_posix()}  정리: python 2_summarize_log.py")


if __name__ == "__main__":
    main()
