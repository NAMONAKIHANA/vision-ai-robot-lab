"""D9 5_failure_cases — 시연 기록에서 실패 사례 2건을 고른다: 멈춘 회를 먼저, 모자라면 가장 오래 걸린 완주 회.

실행: python 5_failure_cases.py     demo_log.csv의 가장 최근 실제 장비 기본 시연을 읽는다
- 멈춘 회: 멈춘 단계 n의 원인은 n단계이거나 그 앞 단계일 수 있다. 의심 단계 번호를 적는다
- 완주한 회도 물체를 떨어뜨렸거나 다른 자리에 놓았으면 실패다. 프로그램은 알지 못하므로 조가 본 것으로 바꿔 적는다
결과: captures/failure_cases.json = {"demo"(그 시연의 시작 시각), "runs", "done", "stopped": [...], "cases": [실패 사례 2건]}
- 빈칸 한 줄은 의심 단계 목록이다.
"""

import csv
import json
from pathlib import Path

CAP = Path("captures")
MODE = "실제 장비"
STAGES = ("촬영", "검출", "좌표변환", "모션+DO")
CASES = 2  # 고를 실패 사례 수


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
    return list(csv.DictReader(text.splitlines(keepends=True)))


def latest_group(rows: list[dict[str, str]], mode: str, variant: str = "기본") -> list[dict[str, str]]:
    """demo_log.csv에서 그 모드·변형(기본)의 가장 최근 시연(시작 시각이 가장 늦은 묶음)."""
    mine = [r for r in rows if r["모드"] == mode and (r.get("변형") or "기본") == variant]
    demos = sorted({r["시연"] for r in mine})
    return [r for r in mine if r["시연"] == demos[-1]] if demos else []


def suspects_of(stage: int) -> list[int]:
    # TODO(빈칸): 멈춘 단계 stage의 원인은 그 단계이거나 앞 단계일 수 있다. 1단계부터 stage단계까지 번호 목록
    # 도움말: range(시작, 끝)은 시작부터 끝 바로 앞까지 정수를 만든다. list(range(2, 5))는 [2, 3, 4]. 끝 값은 포함하지 않는다
    return list(range(1, stage + 1))


def stage_number(result: str) -> int:
    """「3단계 좌표변환」 → 3."""
    return int(result[0])


def run_seconds(row: dict[str, str]) -> float:
    return sum(float(row[f"{s}_s"]) for s in STAGES)


def print_stopped(stopped: list[dict]) -> None:
    for s in stopped:
        names = ", ".join(f"{n} {STAGES[n - 1]}" for n in s["suspects"])
        print(f"  멈춤  {s['run']}회  {s['result']}  의심 단계: {names}")
        print(f"        기록에 적힌 이유: {s['reason']}")


def pick_cases(stopped: list[dict], finished: list[dict[str, str]]) -> list[dict]:
    """멈춘 회를 앞에서부터, 모자라면 완주 회를 오래 걸린 순서로 채운다."""
    cases = [{"kind": "멈춤", **s} for s in stopped]
    cases += [{"kind": "완주, 오래 걸린 회", "run": int(r["회"]), "time": r["시각"], "total_s": round(run_seconds(r), 1)} for r in sorted(finished, key=run_seconds, reverse=True)]
    return cases[:CASES]


def main() -> None:
    group = latest_group(read_csv(Path("demo_log.csv")), MODE)
    if not group:
        raise SystemExit(f"demo_log.csv에 {MODE} 기본 시연이 없습니다. python 9_app.py real로 물체를 먼저 옮기세요.")
    finished = [r for r in group if r["결과"] == "완주"]
    stopped = [
        {"run": int(r["회"]), "time": r["시각"], "result": r["결과"], "reason": r["멈춘 이유"], "suspects": suspects_of(stage_number(r["결과"]))}
        for r in group
        if r["결과"] != "완주"
    ]
    print(f"[{MODE}] 완주 {len(finished)}/{len(group)}")
    print_stopped(stopped)
    cases = pick_cases(stopped, finished)
    print("\n실패 사례 2건 (각각 언제 · 이유 · 실제 장비에서 본 것 · 원인(확인/추측) · 다음에 할 일 다섯 칸을 적는다)")
    for c in cases:
        print(f"  {c['kind']}: {c['run']}회" + (f" ({c['total_s']:g} s)" if "total_s" in c else ""))
    print("완주했어도 물체를 떨어뜨렸거나 다른 자리에 놓은 회가 있으면 그 회를 먼저 적습니다.")

    out = {"demo": group[0]["시연"], "runs": len(group), "done": len(finished), "stopped": stopped, "cases": cases}
    CAP.mkdir(parents=True, exist_ok=True)
    (CAP / "failure_cases.json").write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"저장: {CAP.as_posix()}/failure_cases.json")


if __name__ == "__main__":
    main()
