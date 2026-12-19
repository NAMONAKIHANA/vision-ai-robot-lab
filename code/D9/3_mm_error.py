"""D9 3_mm_error — 파이프라인이 로봇에 보낸 물체 위치와 줄자로 잰 물체 위치의 mm 차이를 구해 mm_error.json에 저장한다.

실행: python 3_mm_error.py          실제 장비: demo_log.csv의 가장 최근 실제 장비 기본 시연 + captures/final_ruler.csv (줄자로 잰 값)
      python 3_mm_error.py sample   연습: 가장 최근 연습 기본 시연 + 정해 둔 예시 줄자값 (줄자 없이 연습. 결과는 captures/sample/에 쓴다)
- 파이프라인 값 = 1_demo.py(연습)나 9_app.py real(실제 장비)이 회마다 demo_log.csv에 남긴 물체_X_mm, 물체_Y_mm (로봇이 가려던 물체 자리. 3단계 좌표변환이 만든 베이스 좌표에 D6 오프셋을 더한 값. D8 pick_place_log.csv의 object_x_mm)
- 줄자 값 = captures/final_ruler.csv. 열: 회, 줄자_X_mm, 줄자_Y_mm. 로봇 베이스 기준 물체 중심 X, Y를 줄자로 잰다 (D6 실습 4와 같은 +X, +Y 방향). 같은 물체를 한 번 더 재서 줄자2_X_mm, 줄자2_Y_mm 열에 적으면 줄자 값은 두 값의 평균이 되고, 두 값의 차이로 줄자 읽기 오차를 낸다
- 완주하지 못한 회(물체_X_mm가 빈 회)는 파이프라인 값이 없어 빼고, 줄자 값이 없는 회도 뺀다
결과: captures/mm_error.json = {"day", "what", "unit", "practice", "n"(회 수), "mean_abs_mm"(X, Y 축별 평균 절대 오차), "max_abs_mm", "mean_radial_mm"(평면 오차 평균), "max_radial_mm", "rows": [{"name", "measured_mm", "reference_mm", "error_mm"}], "runs": [{"run", "radial_mm", "read_mm"(두 번 잰 회만)}], "ruler_read_mean_mm", "ruler_read_max_mm"(두 번 잰 회가 있을 때만)}
- 행: 회마다 X, Y 두 행. measured_mm은 파이프라인 값, reference_mm은 줄자 값이다
- 4_mm_chain.py가 D2, D5, D6, D7의 같은 모양 파일과 이어서 오차 사슬 표를 만든다. D5~D7은 평면 거리 평균이라 D9는 mean_radial_mm으로 견준다(축별 평균 mean_abs_mm은 X, Y를 따로 센 값이라 평면 평균보다 작다). 연습 파일은 practice가 true다.
- 빈칸 두 줄은 한 축의 오차와 평면 오차를 구하는 함수다.
"""

import csv
import json
import sys
from pathlib import Path

PRACTICE = "sample" in sys.argv[1:]  # 줄자 없이 연습: 실제로 잰 captures 파일은 건드리지 않는다
CAP = Path("captures/sample") if PRACTICE else Path("captures")
MODE = "연습" if PRACTICE else "실제 장비"
# 연습 예시 줄자 차이(mm, 파이프라인 − 줄자, (X, Y)). 회 순서대로 돌려 쓴다. 4번째 값만 일부러 크다
EXAMPLE_ERROR_MM = [(1.5, -2.0), (-3.0, 1.0), (2.0, 2.5), (-22.0, 9.0), (0.5, -1.0)]
# 연습 예시 줄자 읽기 차이(mm, 같은 물체를 두 번 잰 값의 차이 (X, Y)). 줄자는 눈금 0.5 mm로 읽어도 물체 중심을 짚는 손에 따라 1~2 mm 흔들린다
EXAMPLE_READ_MM = [(0.5, -1.0), (-1.0, 0.5), (1.5, 1.0), (-0.5, -1.5), (1.0, 0.5)]


def read_csv(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        return []
    raw = path.read_bytes()
    try:
        text = raw.decode("utf-8-sig")
    except UnicodeDecodeError:  # 한국어 Windows 엑셀의 「CSV (쉼표로 분리)」는 cp949로 저장한다
        try:
            text = raw.decode("cp949")
        except UnicodeDecodeError:
            raise SystemExit(f"{path.as_posix()}를 읽지 못했습니다. 「CSV UTF-8(쉼표로 분리)」로 다시 저장하세요.") from None
    return list(csv.DictReader(text.splitlines()))


def latest_group(rows: list[dict[str, str]], mode: str, variant: str = "기본") -> list[dict[str, str]]:
    """demo_log.csv에서 그 모드·변형(기본 / 정렬)의 가장 최근 시연(시작 시각이 가장 늦은 묶음)."""
    mine = [r for r in rows if r["모드"] == mode and (r.get("변형") or "기본") == variant]
    demos = sorted({r["시연"] for r in mine})
    return [r for r in mine if r["시연"] == demos[-1]] if demos else []


def axis_error(pipeline_mm: float, ruler_mm: float) -> float:
    # TODO(빈칸 1): 한 축의 오차 = 파이프라인 값 − 줄자 값 (mm). 부호를 남긴다. +이면 파이프라인이 줄자보다 크다
    return ____


def radial_mm(ex: float, ey: float) -> float:
    # TODO(빈칸 2): 평면 오차 = X 오차와 Y 오차를 직각으로 더한 길이 (mm). 제곱의 합의 제곱근이다
    return ____


def pipeline_positions() -> list[tuple[int, str, float, float]]:
    """(회, 물체 이름, 파이프라인 X, Y) 목록. demo_log.csv의 가장 최근 기본 시연에서 완주한 회만."""
    group = latest_group(read_csv(Path("demo_log.csv")), MODE)
    if not group:
        raise SystemExit(f"demo_log.csv에 {MODE} 기본 시연이 없습니다. {'python 1_demo.py를 먼저 실행하세요' if PRACTICE else 'python 9_app.py real로 물체를 먼저 옮기세요'}.")
    found = [(int(r["회"]), r["물체"], float(r["물체_X_mm"]), float(r["물체_Y_mm"])) for r in group if r.get("물체_X_mm")]
    if not found:
        raise SystemExit("그 시연에 완주한 회가 없어 파이프라인 값이 없습니다.")
    return found


def ruler_positions(found: list[tuple[int, str, float, float]]) -> tuple[dict[int, tuple[float, float]], dict[int, float]]:
    """회 → 줄자 (X, Y), 회 → 줄자 읽기 차이(mm). 읽기 차이는 같은 물체를 두 번 잰 값의 평면 차이다.
    연습이면 파이프라인 값에서 예시 차이를 뺀 값과 예시 읽기 차이를 쓴다. 실제 장비는 줄자2 열이 있는 회만 읽기 차이가 있고, 그 회의 줄자 값은 두 번 잰 값의 평균이다."""
    positions, reads = {}, {}
    if PRACTICE:
        for run, _, x, y in found:
            ex, ey = EXAMPLE_ERROR_MM[(run - 1) % len(EXAMPLE_ERROR_MM)]
            dx, dy = EXAMPLE_READ_MM[(run - 1) % len(EXAMPLE_READ_MM)]
            positions[run] = (x - ex, y - ey)
            reads[run] = (dx**2 + dy**2) ** 0.5
        return positions, reads
    path = CAP / "final_ruler.csv"
    if not path.exists():
        raise SystemExit(f"{path.as_posix()}가 없습니다. 열 5개(회, 줄자_X_mm, 줄자_Y_mm, 줄자2_X_mm, 줄자2_Y_mm)를 메모장이나 엑셀로 만드세요.")
    for r in read_csv(path):
        if not r.get("줄자_X_mm"):
            continue
        run, x, y = int(r["회"]), float(r["줄자_X_mm"]), float(r["줄자_Y_mm"])
        if r.get("줄자2_X_mm") and r.get("줄자2_Y_mm"):
            x2, y2 = float(r["줄자2_X_mm"]), float(r["줄자2_Y_mm"])
            reads[run] = ((x2 - x) ** 2 + (y2 - y) ** 2) ** 0.5
            x, y = (x + x2) / 2, (y + y2) / 2
        positions[run] = (x, y)
    return positions, reads


def reading_note(runs: list[dict], reads: dict[int, float]) -> dict:
    """줄자 읽기 차이를 출력하고 mm_error.json에 더할 값을 돌려준다. 두 번 잰 회가 없으면 빈 dict."""
    mine = [reads[r["run"]] for r in runs if r["run"] in reads]
    if not mine:
        print("줄자를 한 번만 잰 값이라 읽기 차이를 모릅니다. final_ruler.csv에 줄자2_X_mm, 줄자2_Y_mm(같은 물체를 한 번 더 잰 값)를 더하면 줄자가 몇 mm 흔들리는지 나옵니다.")
        return {}
    mean, top = sum(mine) / len(mine), max(mine)
    buried = [f"{r['run']}회" for r in runs if r["run"] in reads and r["radial_mm"] <= top]
    print(f"줄자 읽기 차이(같은 물체를 두 번 잰 평면 차이) 평균 {mean:.1f} mm, 최대 {top:.1f} mm")
    print("평면 오차가 이 최대 읽기 차이 이하인 회: " + (", ".join(buried) or "없음") + " — 줄자가 흔들리는 크기라 그 회의 오차는 단계 비교에 쓰지 않는다")
    return {"ruler_read_mean_mm": round(mean, 3), "ruler_read_max_mm": round(top, 3)}


def main() -> None:
    found = pipeline_positions()
    ruler, reads = ruler_positions(found)
    rows, runs = [], []
    print("회  물체    X(파이프라인 / 줄자 / 오차)     Y(파이프라인 / 줄자 / 오차)   평면 오차")
    for run, name, px, py in found:
        if run not in ruler:
            print(f"{run:<3} {name}  줄자 값이 없어 뺍니다")
            continue
        rx, ry = ruler[run]
        ex, ey = axis_error(px, rx), axis_error(py, ry)
        flat = radial_mm(ex, ey)
        rows += [
            {"name": f"{run}회 X", "measured_mm": round(px, 2), "reference_mm": round(rx, 2), "error_mm": round(ex, 2)},
            {"name": f"{run}회 Y", "measured_mm": round(py, 2), "reference_mm": round(ry, 2), "error_mm": round(ey, 2)},
        ]
        runs.append({"run": run, "radial_mm": round(flat, 2), **({"read_mm": round(reads[run], 2)} if run in reads else {})})
        print(f"{run:<3} {name:<6} {px:8.1f} {rx:8.1f} {ex:+6.1f}   {py:8.1f} {ry:8.1f} {ey:+6.1f}   {flat:6.1f} mm")
    if not rows:
        raise SystemExit("줄자 값과 짝이 맞는 회가 없습니다. final_ruler.csv의 회 번호가 demo_log.csv의 회와 같은지 보세요.")
    errors = [r["error_mm"] for r in rows]
    mean_abs = sum(abs(e) for e in errors) / len(errors)
    max_abs = max(abs(e) for e in errors)
    worst = max(runs, key=lambda r: r["radial_mm"])
    radial = [r["radial_mm"] for r in runs]
    mean_radial = sum(radial) / len(radial)
    print(f"축별 평균 절대 오차 {mean_abs:.2f} mm, 최대 {max_abs:.2f} mm · 평면 오차 평균 {mean_radial:.2f} mm, 가장 큰 회: {worst['run']}회 {worst['radial_mm']:.1f} mm")
    note = reading_note(runs, reads)
    out = {
        "day": "D9",
        "what": "파이프라인이 로봇에 보낸 물체 위치와 줄자로 잰 물체 위치의 평면 거리 (회마다. 행은 X, Y 따로)",
        "unit": "mm",
        "practice": PRACTICE,
        "n": len(runs),
        "mean_abs_mm": round(mean_abs, 3),
        "max_abs_mm": round(max_abs, 3),
        "mean_radial_mm": round(mean_radial, 3),
        "max_radial_mm": round(worst["radial_mm"], 3),
        "rows": rows,
        "runs": runs,
        **note,
    }
    CAP.mkdir(parents=True, exist_ok=True)
    (CAP / "mm_error.json").write_text(json.dumps(out, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"저장: {CAP.as_posix()}/mm_error.json")
    if PRACTICE:
        print("연습 줄자값은 정해 둔 예시다. 실제 장비에서는 줄자로 잰 값을 captures/final_ruler.csv에 적는다.")


if __name__ == "__main__":
    main()
