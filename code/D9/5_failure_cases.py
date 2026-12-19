"""D9 5_failure_cases — 시연 기록에서 실패 사례를 두 종류로 찾는다: 멈춘 회, 완주했지만 줄자 오차가 큰 회.

실행: python 5_failure_cases.py          실제 장비: demo_log.csv의 가장 최근 실제 장비 기본 시연 + captures/mm_error.json
      python 5_failure_cases.py sample   연습: 연습 기본 시연 + captures/sample/mm_error.json (3_mm_error.py sample을 먼저)
- 멈춘 회: 멈춘 단계 n의 원인은 n단계이거나 그 앞 단계일 수 있다. 의심 단계 번호를 적는다
- 조용한 실패: 2_run_all.py는 「완주」인데 3_mm_error.py의 평면 오차가 기준(LIMIT_MM)을 넘은 회. 완주 k/N만 보면 놓친다
- 기준 LIMIT_MM은 실제 장비면 D6 submit.py의 PASS_LIMIT_MM(강사가 칠판에 적은 값)이다. 연습은 PASS_LIMIT_MM이 채워져 있어도 항상 DEFAULT_LIMIT_MM(10 mm)을 쓴다. 연습 줄자값(예시)은 이 기준으로 4번째 회만 조용한 실패가 된다
- 4_mm_chain.py를 먼저 실행했으면 오차 사슬에서 가장 큰 위치 단계를 의심 단계에 덧붙여 보여 준다
- sample은 연습 시연이 모두 완주라 멈춘 회가 없다. 대신 ../D8/run_log.csv의 연습 줄 가운데 멈춘 회(D8 실습 4에서 일부러 망가뜨린 실행)로 의심 단계를 보여 주고 failure_cases.json의 d8_stopped에 넣는다
결과: captures/failure_cases.json = {"limit_mm", "runs", "done", "accurate", "stopped": [...], "silent": [...], "cases": [실패 사례 2건]}
- 빈칸 두 줄은 의심 단계 목록과 조용한 실패 판정이다.
"""

import csv
import json
import re
import sys
from pathlib import Path

PRACTICE = "sample" in sys.argv[1:]
CAP = Path("captures/sample") if PRACTICE else Path("captures")
MODE = "연습" if PRACTICE else "실제 장비"
DEFAULT_LIMIT_MM = 10.0  # 연습에서만 쓰는 기준. 실제 장비는 D6 PASS_LIMIT_MM을 쓴다
STAGES = ("촬영", "검출", "좌표변환", "모션+DO")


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


def d6_limit() -> float | None:
    """D6 submit.py의 PASS_LIMIT_MM. 비어 있으면 None."""
    path = Path("../D6/submit.py")
    match = re.search(r"^PASS_LIMIT_MM\s*=\s*([\d.]+)", path.read_text(encoding="utf-8"), re.MULTILINE) if path.exists() else None
    return float(match.group(1)) if match else None


def suspects_of(stage: int) -> list[int]:
    # TODO(빈칸 1): 멈춘 단계 stage의 원인은 그 단계이거나 앞 단계일 수 있다. 1단계부터 stage단계까지 번호 목록
    # 도움말: range(시작, 끝)은 시작부터 끝 바로 앞까지 정수를 만든다. list(range(2, 5))는 [2, 3, 4]. 끝 값은 포함하지 않는다
    return ____


def is_silent(radial_mm: float, limit_mm: float) -> bool:
    # TODO(빈칸 2): 완주한 회의 평면 오차가 기준 limit_mm을 넘으면 조용한 실패다
    return ____


def stage_number(result: str) -> int:
    """「3단계 좌표변환」 → 3."""
    return int(result[0])


def d8_practice_stops() -> list[dict]:
    """D8 run_log.csv의 연습 줄 가운데 멈춘 회. D8 실습 4에서 일부러 망가뜨린 실행이라 단계마다 멈춘 이유가 다르다."""
    return [
        {"result": r["결과"], "reason": r["멈춘 이유"], "suspects": suspects_of(stage_number(r["결과"]))}
        for r in read_csv(Path("../D8/run_log.csv"))
        if r["모드"] == "연습" and r["결과"] != "완주"
    ]


def print_stopped(stopped: list[dict]) -> None:
    for s in stopped:
        names = ", ".join(f"{n} {STAGES[n - 1]}" for n in s["suspects"])
        where = f"{s['run']}회  " if "run" in s else ""
        print(f"  멈춤  {where}{s['result']}  의심 단계: {names}")
        print(f"        기록에 적힌 이유: {s['reason']}")


def main() -> None:
    limit = DEFAULT_LIMIT_MM if PRACTICE else d6_limit()
    if limit is None:
        raise SystemExit("기준 오차를 모릅니다. 강사가 정한 값(mm)을 ../D6/submit.py의 PASS_LIMIT_MM에 넣으세요.")
    group = latest_group(read_csv(Path("demo_log.csv")), MODE)
    if not group:
        raise SystemExit(f"demo_log.csv에 {MODE} 기본 시연이 없습니다. {'python 1_demo.py를 먼저 실행하세요' if PRACTICE else 'python 9_app.py real로 물체를 먼저 옮기세요'}.")
    err_path = CAP / "mm_error.json"
    if not err_path.exists():
        raise SystemExit(f"{err_path.as_posix()}가 없습니다. python 3_mm_error.py{' sample' if PRACTICE else ''}를 먼저 실행하세요.")
    radial = {r["run"]: r["radial_mm"] for r in json.loads(err_path.read_text(encoding="utf-8"))["runs"]}
    chain_path = Path("captures/mm_chain.json")
    chain = json.loads(chain_path.read_text(encoding="utf-8")) if chain_path.exists() else {}

    stopped, silent = [], []
    for r in group:
        run = int(r["회"])
        if r["결과"] != "완주":
            stopped.append({"run": run, "result": r["결과"], "reason": r["멈춘 이유"], "suspects": suspects_of(stage_number(r["결과"]))})
        elif run in radial and is_silent(radial[run], limit):
            silent.append({"run": run, "radial_mm": radial[run]})
    done = len(group) - len(stopped)
    measured = sum(1 for r in group if r["결과"] == "완주" and int(r["회"]) in radial)
    accurate = measured - len(silent)

    print(f"[{MODE}] 완주 {done}/{len(group)}  오차 {limit:g} mm 이내까지 맞은 회 {accurate}/{len(group)} (줄자로 잰 완주 {measured}회 중)")
    print_stopped(stopped)
    for s in silent:
        print(f"  조용한 실패  {s['run']}회  완주했지만 평면 오차 {s['radial_mm']:.1f} mm (기준 {limit:g} mm)")
    if chain.get("largest_xy"):
        mixed = "" if PRACTICE or not chain.get("practice_mixed") else " (연습 값이 섞여 있어 실제 장비 값이 아닐 수 있다)"
        print(f"오차 사슬에서 위치 오차가 가장 큰 단계: {chain['largest_xy']} (4_mm_chain.py). 조용한 실패의 의심 단계 후보다.{mixed}")
    d8_stopped = d8_practice_stops() if PRACTICE else []
    if d8_stopped:
        print("\n연습 시연은 모두 완주라 멈춘 회가 없다. D8 연습 기록(실습 4에서 일부러 망가뜨린 실행)의 멈춘 회로 의심 단계를 본다:")
        print_stopped(d8_stopped)

    cases = []
    worst = max((r for r in group if r["결과"] == "완주" and int(r["회"]) in radial), key=lambda r: radial[int(r["회"])], default=None)
    if worst:
        run = int(worst["회"])
        kind = "조용한 실패" if is_silent(radial[run], limit) else "완주, 오차 가장 큰 회"
        cases.append({"kind": kind, "run": run, "radial_mm": radial[run], "time": worst["시각"]})
    if stopped:
        first = stopped[0]
        cases.append({"kind": "멈춤", "run": first["run"], "result": first["result"], "reason": first["reason"], "suspects": first["suspects"]})
    elif done:
        slow = max((r for r in group if r["결과"] == "완주"), key=lambda r: sum(float(r[f"{s}_s"]) for s in STAGES))
        cases.append({"kind": "가장 오래 걸린 회", "run": int(slow["회"]), "time": slow["시각"]})
    print("\n실패 사례 2건 (각각 언제 · 이유 · 실제 장비에서 본 것 · 원인(확인/추측) · 다음에 할 일 다섯 칸을 결과보고서 5쪽에 적는다)")
    for c in cases:
        print(f"  {c['kind']}: {c['run']}회")

    out = {"limit_mm": limit, "runs": len(group), "done": done, "accurate": accurate, "stopped": stopped, "silent": silent, "cases": cases, **({"d8_stopped": d8_stopped} if d8_stopped else {})}
    CAP.mkdir(parents=True, exist_ok=True)
    (CAP / "failure_cases.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"저장: {CAP.as_posix()}/failure_cases.json")


if __name__ == "__main__":
    main()
