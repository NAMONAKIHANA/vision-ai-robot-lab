"""D9 제출 확인 — 오늘 낼 파일이 있는지 본다.

실행: python submit.py
- D9에는 숫자로 넣을 변수가 없다. 손으로 적는 것은 captures/final_ruler.csv(줄자로 잰 값)와 결과보고서다. 나머지는 스크립트가 demo_log.csv와 captures 폴더에 저장한 파일에서 읽는다.
- 실습마다 항목이 「통과」인지 본다. 마지막 줄이 「모두 통과」면 강사에게 보여 준다.
- 실습 1은 실제 장비 리허설 2회의 결과를 본다. 본 시연은 11:00(DEMO_START) 이후에 켠 앱의 가장 최근 묶음이다. 실습 3은 그 묶음을 보고, 실습 4는 그 묶음으로 만든 파일인지 본다. 리허설 결과로는 실습 4가 통과하지 않는다.
- 카메라도 로봇도 쓰지 않는다. 파일만 읽는다.
"""

import csv
import json
import re
from pathlib import Path

CAP = Path("captures")
STAGES = ("촬영", "검출", "좌표변환", "모션+DO")
REHEARSAL_RUNS = 2  # 실습 1 리허설 횟수
DEMO_START = "11:00"  # 실습 1은 10:45에 끝나고 실습 3은 11:15에 시작한다. 이 시각 이후에 켠 앱의 줄이 본 시연이다
NO_MAIN = f"{DEMO_START} 이후에 앱을 새로 켜서 시연한 줄이 없다. 실습 3 차례에 python 9_app.py real을 새로 켜고 물체를 옮긴다"
RULER_COLS = ("줄자_X_mm", "줄자_Y_mm", "줄자2_X_mm", "줄자2_Y_mm")
missing = []


def check(label, ok, detail="", fail="없음", passed="통과"):
    """항목 하나를 출력하고, 통과가 아니면 남은 항목에 넣는다."""
    print(f"  {passed if ok else fail}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        missing.append(label)


def in_range(value, low, high):
    try:
        return low <= float(value) <= high
    except (TypeError, ValueError):
        return False


def read_csv(path):
    """CSV를 줄 목록으로 읽는다. 파일이 없거나 UTF-8이 아니면 빈 목록."""
    try:
        with path.open(encoding="utf-8-sig", newline="") as f:
            return [{k: (v or "").strip() for k, v in row.items() if k} for row in csv.DictReader(f)]
    except (OSError, UnicodeDecodeError, csv.Error):
        return []


def read_json(path):
    """JSON 객체를 읽는다. 파일이 없거나 깨졌으면 빈 dict."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def items(data, key):
    """data[key]가 목록이면 그 안의 dict만. 아니면 빈 목록."""
    value = data.get(key)
    return [x for x in value if isinstance(x, dict)] if isinstance(value, list) else []


def names(data, key):
    value = data.get(key)
    return [x for x in value if isinstance(x, str)] if isinstance(value, list) else []


def sub(data, key):
    value = data.get(key)
    return value if isinstance(value, dict) else {}


def why_missing(path, make):
    """파일이 없을 때 붙일 설명. 있는데 못 읽었으면 그 이유를 말한다."""
    if not path.exists():
        return make
    return f"{path.as_posix()}가 비었거나 읽지 못했다(CSV는 「CSV UTF-8(쉼표로 분리)」로 저장). {make}"


def const(name, default):
    """2_summarize_log.py 맨 위의 횟수 상수 DEMO_RUNS. 실습 3 본 시연 횟수(물체 수 × 2)다."""
    try:
        text = Path("2_summarize_log.py").read_text(encoding="utf-8")
    except OSError:
        return default
    match = re.search(rf"^{name}\s*=\s*(\d+)", text, re.MULTILINE)
    return int(match.group(1)) if match else default


def blanks_left(script):
    """그 스크립트에 return ____ 빈칸이 남았으면 True."""
    try:
        return bool(re.search(r"^\s*return ____\s*$", Path(script).read_text(encoding="utf-8"), re.MULTILINE))
    except OSError:
        return False


def fill_first(script, make):
    """파일을 만드는 명령 앞에, 빈칸이 남았으면 채우라는 말을 붙인다."""
    return f"{script}의 빈칸(____)을 먼저 채운 뒤 {make}" if blanks_left(script) else make


def main_group(rows):
    """본 시연 묶음: 시연 값(앱을 켠 시각)의 시:분이 DEMO_START 이후인 실제 장비 묶음 가운데 가장 최근 것."""
    mine = [r for r in rows if r.get("모드") == "실제 장비" and (r.get("변형") or "기본") == "기본" and r.get("시연", "")[-5:] >= DEMO_START]
    demos = sorted({r.get("시연", "") for r in mine})
    return [r for r in mine if r.get("시연", "") == demos[-1]] if demos else []


def times_ok(rows):
    return all(in_range(r.get(f"{s}_s"), 0, 600) for r in rows for s in STAGES)


def lab1(demo, n):
    print("실습 1. 실제 장비 시연 준비와 리허설")
    ruler_path = CAP / "final_ruler.csv"
    ruler = read_csv(ruler_path)
    full = [r for r in ruler if all(in_range(r.get(c), -3000, 3000) for c in RULER_COLS)]
    detail = f"{len(full)}줄" if ruler else why_missing(ruler_path, "열 5개(회, 줄자_X_mm, 줄자_Y_mm, 줄자2_X_mm, 줄자2_Y_mm)를 메모장이나 엑셀로 만든다")
    if ruler and len(full) < n:
        detail += f". 숫자 4열이 다 채워진 줄이 {n}줄 필요하다. 같은 물체를 한 번 더 잰 줄자2 열도 적는다"
    check(f"captures/final_ruler.csv에 물체 자리 {n}곳 (줄자 두 번 잰 값)", len(full) >= n, detail)
    real = [r for r in demo if r.get("모드") == "실제 장비"]
    results = " ".join("완주" if r.get("결과") == "완주" else "멈춤" for r in real)
    check(f"demo_log.csv에 실제 장비 리허설 {REHEARSAL_RUNS}회 이상", len(real) >= REHEARSAL_RUNS, f"{len(real)}회: {results}" if real else why_missing(Path("demo_log.csv"), "python 9_app.py real로 1번 자리, 2번 자리 물체를 옮긴다. 앱이 「동작」 한 번마다 한 줄을 남긴다"))
    err = read_json(CAP / "mm_error.json")
    check("captures/mm_error.json (실제 장비 줄자 오차, 1회 이상)", err.get("practice") is False and bool(items(err, "runs")), f"{len(items(err, 'runs'))}회" if err else fill_first("3_mm_error.py", "python 3_mm_error.py를 실행한다(final_ruler.csv가 먼저 필요)"))
    chain = read_json(CAP / "mm_chain.json")
    check("captures/mm_chain.json에 D9 줄", any(s.get("day") == "D9" for s in items(chain, "stages")), "" if chain else "python 4_mm_chain.py를 실행한다. 3_mm_error.py를 먼저 해야 D9 줄이 나온다")
    fail = read_json(CAP / "failure_cases.json")
    detail = f"조용한 실패 {len(items(fail, 'silent'))}회, 멈춘 회 {len(items(fail, 'stopped'))}회" if fail else fill_first("5_failure_cases.py", "python 5_failure_cases.py를 실행한다. 3_mm_error.py를 먼저 해야 한다")
    check("captures/failure_cases.json", bool(items(fail, "cases")), detail)
    log = read_csv(Path("../D8/run_log.csv"))
    real = sorted((r for r in log if r.get("모드") == "실제 장비" and r.get("결과") == "완주"), key=lambda r: r.get("시각", ""))[:3]
    ok = len(real) == 3 and times_ok(real)
    detail = "D8 실습 3의 실제 장비 완주 줄이 3개 있어야 한다. python 2_summarize_log.py ../D8/run_log.csv로 본다"
    if ok:
        mean = sum(sum(float(r[f"{s}_s"]) for s in STAGES) for r in real) / 3
        detail = f"한 회 평균 {mean:.1f} s, {n}회 예상 {mean * n:.1f} s"
    check("실물 측정: ../D8/run_log.csv의 실제 장비 완주 3회로 한 회 시간 어림", ok, detail)


def lab2():
    print("실습 2. D8 기록 정리")
    summary = read_json(CAP / "summary_run_log.json")
    groups = {name: g for name, g in summary.items() if "실제 장비" in name and isinstance(g, dict)}
    detail = "python 2_summarize_log.py ../D8/run_log.csv를 실행한다" if not summary else "실제 장비 묶음이 없다. ../D8/run_log.csv에 실제 장비 줄이 있어야 한다(D8 실습 3)"
    check("captures/summary_run_log.json의 실제 장비 묶음", bool(groups), "" if groups else detail)
    for name, g in groups.items():
        stops = {k: v for k, v in sub(g, "results").items() if k != "완주"}
        print(f"    {name}: {g.get('runs')}회, 완주 {g.get('done')}, 멈춤 {stops or '없음'}")


def lab3(demo, n):
    print("실습 3. 조별 실제 장비 앱 시연")
    ruler = read_csv(CAP / "final_ruler.csv")
    group = main_group(demo)
    note = f"{len(group)}회: " + " ".join("완주" if r.get("결과") == "완주" else "멈춤" for r in group) if group else NO_MAIN
    check(f"demo_log.csv에 실제 장비 본 시연 {n}회 ({DEMO_START} 이후에 켠 앱의 가장 최근 묶음)", bool(group), note, passed="통과" if len(group) >= n else f"통과({len(group)}/{n}회)")
    if group and len(group) < n:
        print(f"  참고  실제 장비 시연이 {len(group)}/{n}회만 있다. 1차가 다 되지 않아 2차를 하지 않았으면 그대로 둔다. 비상정지로 하지 않은 회는 강사에게 알린다")
    done = {r.get("회") for r in group if r.get("결과") == "완주"}
    have = {r.get("회") for r in ruler if all(r.get(c) for c in RULER_COLS[:2])}
    short = sorted(done - have, key=lambda x: int(x) if x.isdigit() else 0)
    check("완주한 회마다 final_ruler.csv에 줄자 값 (회 번호가 demo_log.csv와 같다)", bool(done) and not short, f"줄자 값이 없는 회: {', '.join(short)}" if short else "" if done else "완주한 회가 있어야 맞춰 볼 수 있다")
    moved = {r.get("물체") for r in group if r.get("물체")}
    own = sorted(moved & set(sub(read_json(Path("../D7/place.json")), "by_class")))  # 앱은 by_class에 있는 클래스만 그 클래스의 격자에 놓는다. 없으면 모두 같은 격자의 다음 칸이다
    detail = f"옮긴 클래스 {sorted(moved)}. D5 2_pick_target.py의 TARGET을 다른 클래스 번호로 바꿔 한 개 더 옮긴다"
    if len(moved) >= 2:
        detail = f"옮긴 클래스 {sorted(moved)} 가운데 ../D7/place.json의 by_class에 있는 것은 {own}. D7에서 python 1_save_place.py class로 클래스별 놓을 곳을 만든다"
    check("demo_log.csv 실제 장비 시연에 클래스 2개 이상, 클래스마다 놓을 곳이 따로 있다", len(own) >= 2, f"클래스별 놓을 곳이 있는 클래스 {own}" if len(own) >= 2 else detail)


def stale_note(run, data, again):
    """data가 본 시연 묶음(run)의 것이 아니면 그 이유. 맞으면 빈 문자열."""
    if not run:
        return again
    if data and data.get("demo") != run:
        return "이 파일은 다른 시연(리허설) 묶음으로 만들었다. 본 시연이 끝난 뒤 다시 실행한다"
    return ""


def lab4_summary(run, again):
    summary = read_json(CAP / "summary_demo_log.json")
    g = sub(summary, f"시연 {run}  실제 장비") if run else {}
    case = sub(g, "failure_case")
    detail = again if not run else "python 2_summarize_log.py를 실행한다"
    if g:
        stops = " · ".join(f"{k} {v}" for k, v in sub(g, "results").items() if k != "완주")
        detail = f"완주 {g.get('done')}/{g.get('runs')}  멈춘 단계: {stops or '없음'}  가장 오래 걸린 단계: {g.get('slowest_stage') or '없음'}"
    check("captures/summary_demo_log.json의 가장 최근 실제 장비 시연 묶음", bool(g), detail)
    check("failure_case (처음 멈춘 회, 모두 완주면 가장 오래 걸린 회의 시각·결과·멈춘 이유)", bool(case.get("result")), f"{case.get('time')}  {case.get('result')}  {case.get('reason')}" if case else "2_summarize_log.py가 만든다. 위 항목을 먼저 통과시킨다")


def lab4_error(run, again):
    err = read_json(CAP / "mm_error.json")
    note = stale_note(run, err, again)
    ok = bool(run) and not note and err.get("practice") is False and bool(items(err, "runs"))
    detail = f"{len(items(err, 'runs'))}회, 축별 평균 절대 오차 {err.get('mean_abs_mm')} mm, 최대 {err.get('max_abs_mm')} mm" if ok else note or "python 3_mm_error.py를 실행한다(final_ruler.csv가 먼저 필요)"
    check("captures/mm_error.json (본 시연 묶음의 줄자 오차)", ok, detail)
    chain = read_json(CAP / "mm_chain.json")
    d9 = next((s for s in items(chain, "stages") if s.get("day") == "D9"), {})
    others = [f"{s.get('day')} {s.get('source')}" for s in items(chain, "stages") if s.get("day") != "D9" and s.get("source") != "실제 장비"] + [f"{d} 없음" for d in names(chain, "missing")]
    note = stale_note(run, d9, again)
    ok = bool(run) and not note and d9.get("source") == "실제 장비"
    check("captures/mm_chain.json의 D9 줄이 본 시연 묶음의 실제 장비 값", ok, "" if ok else note or "python 4_mm_chain.py를 실행한다. 3_mm_error.py를 먼저 해야 D9 줄이 본 시연 값으로 나온다")
    if others:
        print(f"    참고 보고서에 값을 쓰지 않는 단계: {', '.join(others)}")


def lab4_failure(run, again):
    fail = read_json(CAP / "failure_cases.json")
    note = stale_note(run, fail, again)
    ok = bool(run) and not note and len(items(fail, "cases")) >= 2
    detail = f"기준 {fail.get('limit_mm')} mm, 완주 {fail.get('done')}/{fail.get('runs')}, 조용한 실패 {len(items(fail, 'silent'))}회" if ok else note or "python 5_failure_cases.py를 실행한다"
    if not fail and d6_limit() is None:
        detail = "../D6/submit.py의 PASS_LIMIT_MM이 비어 있다. 강사가 칠판에 적은 값(mm)을 넣은 뒤 python 5_failure_cases.py를 실행한다"
    check("captures/failure_cases.json의 실패 사례 2건 (본 시연 묶음)", ok, detail)


def lab4(demo):
    print("실습 4. 시연 기록 정리하고 실패 사례 2건")
    group = main_group(demo)  # 리허설 묶음으로는 통과하지 않는다. 본 시연 묶음이 비상정지로 n회 미만이어도 그 묶음으로 만든 파일이면 통과한다
    run = group[0].get("시연", "") if group else ""
    lab4_summary(run, NO_MAIN)
    lab4_error(run, NO_MAIN)
    lab4_failure(run, NO_MAIN)


def d6_limit():
    """D6 submit.py의 PASS_LIMIT_MM. 비어 있거나 파일이 없으면 None."""
    try:
        text = Path("../D6/submit.py").read_text(encoding="utf-8")
    except OSError:
        return None
    match = re.search(r"^PASS_LIMIT_MM\s*=\s*([\d.]+)", text, re.MULTILINE)
    return float(match.group(1)) if match else None


def lab5():
    print("실습 5. 결과보고서 PPT 마무리")
    found = [p for p in (Path("결과보고서.pptx"), Path("결과보고서.pdf")) if p.exists() and p.stat().st_size > 0]
    check("결과보고서.pptx 또는 결과보고서.pdf", bool(found), found[0].as_posix() if found else "쓰던 PPT를 code/D9에 결과보고서.pptx로 저장한다(다른 노트북에서 썼으면 이 폴더로 복사)")


if __name__ == "__main__":
    if not Path("submit.py").exists():
        raise SystemExit("터미널이 code/D9 폴더가 아닙니다. cd code/D9로 옮긴 뒤 다시 실행하세요.")
    rows = read_csv(Path("demo_log.csv"))
    runs = const("DEMO_RUNS", 6)
    lab1(rows, runs)
    lab2()
    lab3(rows, runs)
    lab4(rows)
    lab5()
    print("모두 통과" if not missing else f"남은 항목 {len(missing)}개")
