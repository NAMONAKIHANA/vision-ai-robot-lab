"""D9 실습 2, 4 — 실행 기록을 정리한다: 완주 수, 멈춘 단계별 횟수, 멈춘 이유, 단계별 걸린 시간.

실행: python 2_summarize_log.py                     demo_log.csv (시연마다 따로)
      python 2_summarize_log.py ../D8/run_log.csv   D8 실행 기록 (시연 열이 없어 모드마다 따로)
- 완주 = 2_run_all.py 결과가 「완주」인 회 (DO 켜고 끄는 순서는 D8에서 펜던트로 확인했다)
- 시간은 결과가 「완주」인 회로 낸다. 멈춘 회는 뒤 단계 시간이 비어 있다
- ../D8/run_log.csv를 주면 마지막에 우리 조 시간 어림도 보여 준다: 실제 장비 완주 줄 중 시각이 가장 이른 3회(D8 실습 3)로 한 회 평균, 시연 DEMO_RUNS회(1_demo.py 맨 위 값) 예상 시간, 가장 오래 걸린 단계
- 결과는 captures/summary_<파일 이름>.json에도 저장한다. 실패 사례(failure_case)는 처음 멈춘 회이고, 멈춘 회가 없으면 가장 오래 걸린 회다. 정렬 변형은 따로 묶고 놓을 곳별 횟수(spots)를 더한다
"""

import csv
import json
import re
import sys
from collections import Counter  # Counter: 같은 값이 몇 번 나왔는지 세어 주는 도구
from pathlib import Path

STAGES = ("촬영", "검출", "좌표변환", "모션+DO")  # D8 2_run_all.py와 같은 순서


def load(path: Path) -> list[dict[str, str]]:
    if not path.exists():
        maker = "D8 2_run_all.py" if path.name == "run_log.csv" else "1_demo.py(연습)나 9_app.py real(실제 장비)"  # run_log.csv는 D8이, demo_log.csv는 이 둘이 쓴다
        raise SystemExit(f"{path.as_posix()} 파일이 없습니다. {maker}를 먼저 실행하세요.")
    with path.open(encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    if not rows or "결과" not in rows[0]:
        raise SystemExit(f"{path.as_posix()} 파일에 결과 열이 없습니다. demo_log.csv나 run_log.csv를 주세요.")
    return rows


def summarize(name: str, rows: list[dict[str, str]]) -> dict:
    print(f"\n[{name}]  {len(rows)}회")
    finished = [r for r in rows if r["결과"] == "완주"]
    print(f"완주 {len(finished)}/{len(rows)}")

    stops = Counter(r["결과"] for r in rows)
    counts = []
    for i, s in enumerate(STAGES, 1):
        counts.append(f"{i} {s} {stops[f'{i}단계 {s}']}")
    print("멈춘 단계: " + " · ".join(counts))

    reasons = Counter((r["결과"], r["멈춘 이유"]) for r in rows if r["결과"] != "완주")
    for (stage, reason), n in reasons.most_common():
        nums = [r["회"] for r in rows if (r["결과"], r["멈춘 이유"]) == (stage, reason) and r.get("회")]  # demo_log.csv는 회 번호가 있고 run_log.csv는 없다
        where = f": {', '.join(nums)}회째" if nums else ""
        print(f"  {stage}: {reason}  ({n}건{where})")

    result = {
        "runs": len(rows),
        "done": len(finished),
        "results": dict(stops),
        "reasons": [{"result": st, "reason": why, "n": n} for (st, why), n in reasons.most_common()],
        "avg_s": {},
        "max_s": {},
        "slowest_stage": "",
        "failure_case": {},
        "spots": dict(Counter(r["놓을 곳"] for r in rows if r.get("놓을 곳"))),
    }
    if result["spots"]:
        print("놓을 곳: " + " · ".join(f"{spot} {n}회" for spot, n in result["spots"].items()))
    stopped = [r for r in rows if r["결과"] != "완주"]
    if stopped:
        first = stopped[0]
        result["failure_case"] = {"result": first["결과"], "reason": first["멈춘 이유"], "time": first.get("시각", "")}

    if not finished:
        print("완주한 회가 없어 단계별 시간을 내지 않습니다.")
        return result
    times = {s: [float(r[f"{s}_s"]) for r in finished] for s in STAGES}
    print("단계별 시간 (완주한 회, s): " + " · ".join(f"{s} 평균 {sum(v) / len(v):.1f} 최대 {max(v):.1f}" for s, v in times.items()))
    slow = max(times, key=lambda s: sum(times[s]))
    print(f"가장 오래 걸린 단계: {slow}")
    result["avg_s"] = {s: round(sum(v) / len(v), 2) for s, v in times.items()}
    result["max_s"] = {s: round(max(v), 2) for s, v in times.items()}
    result["slowest_stage"] = slow
    if not stopped:
        worst = max(finished, key=lambda r: sum(float(r[f"{s}_s"]) for s in STAGES))
        result["failure_case"] = {"result": "가장 오래 걸린 회", "reason": worst["멈춘 이유"], "time": worst.get("시각", "")}
    return result


def estimate_demo_time(rows: list[dict[str, str]]) -> None:
    """D8 실제 장비 완주 3회(시각이 가장 이른 3줄)의 평균으로 연속 시연 시간을 어림한다."""
    real = sorted((r for r in rows if r["모드"] == "실제 장비" and r["결과"] == "완주"), key=lambda r: r["시각"])[:3]
    if len(real) < 3:
        print("\n시간 어림: D8 실제 장비 완주 3회가 없어 내지 않습니다.")
        return
    match = re.search(r"^DEMO_RUNS\s*=\s*(\d+)", Path("1_demo.py").read_text(encoding="utf-8"), re.MULTILINE)
    n = int(match.group(1)) if match else 5
    avg = {s: sum(float(r[f"{s}_s"]) for r in real) / 3 for s in STAGES}
    mean = sum(avg.values())
    slow = max(avg, key=avg.get)
    print(f"\n시간 어림 (D8 실제 장비 완주 3회): 한 회 평균 {mean:.1f} s,  {n}회 예상 {mean * n:.1f} s,  가장 오래 걸린 단계 {slow} {avg[slow]:.1f} s ({avg[slow] / mean:.0%})")


def main() -> None:
    path = Path(sys.argv[1]) if len(sys.argv) > 1 else Path("demo_log.csv")
    groups: dict[str, list[dict[str, str]]] = {}
    for r in load(path):
        name = f"시연 {r['시연']}  {r['모드']}" if "시연" in r else f"{path.name}  {r['모드']}"
        if r.get("변형") == "정렬":
            name += "  정렬"  # 정렬 변형은 따로 묶는다. 기본 시연의 k/N에 섞이지 않는다
        groups.setdefault(name, []).append(r)
    summary = {name: summarize(name, rows) for name, rows in groups.items()}
    if path.name == "run_log.csv":
        estimate_demo_time(load(path))
    out = Path("captures") / f"summary_{path.stem}.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(summary, ensure_ascii=False, indent=2), encoding="utf-8")


if __name__ == "__main__":
    main()
