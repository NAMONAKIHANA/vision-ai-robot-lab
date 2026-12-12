"""D2 제출 확인 — 오늘 낼 파일이 있는지 보고, 줄자와 자로 잰 값을 넣는다.

실행: python submit.py
- 아래 네 변수에 직접 잰 값이나 칠판에서 옮긴 값을 숫자로 넣는다. 나머지 값은 스크립트가 captures 폴더에 저장한 파일에서 읽는다.
- 실습마다 항목이 「통과」인지 본다. 마지막 줄이 「모두 통과」면 강사에게 보여 준다.
- captures/sample 폴더의 연습 영상 결과는 세지 않는다. 카메라로 찍은 결과만 센다.
- 보는 것: 파일이 있는지, 손으로 넣은 값이 숫자이고 범위 안인지, 찾은 개수가 놓은 개수와 맞는지, 장면 과제를 7_scene_runs.py로 실행했는지.
- 안 보는 것: 마스크·물체 그림이 실물과 맞는지, H_MIN·MIN_AREA를 잘 골랐는지, 각도가 실물과 맞는지. 높이는 오차가 5 mm보다 크면 「통과(오차 큼)」로 알려 주기만 한다.
  many 장면의 찾은 개수가 놓은 개수와 달라도 「통과(개수 다름)」로 알려 주기만 한다(관찰 장면이다).
"""

import csv
import json
import math
from pathlib import Path

# 실습 3, 5: 강사가 칠판에 적은, 작업대에 놓은 물체 수 (개). 얇은 판·카드·부스러기는 세지 않는다. 예: 4
PLACED_COUNT = None
# 실습 1: 줄자로 잰 카메라 앞면에서 작업대 가운데까지 거리 (mm). 예: 412
TAPE_CENTER_MM = None
# 실습 2, 3, 4: 자(캘리퍼)로 잰 물체 높이 (mm), 0.5 mm 단위. 물체 표(3_find_objects.py)의 #0, #1, #2 순서, 위에서 아래.
# 물체가 3개가 아니면 목록 길이를 물체 수에 맞춘다. 예(물체 4개): [18.5, 32.0, 47.5, 12.0]
RULER_HEIGHTS_MM = [None, None, None]
# 실습 4: 가운데·가장자리에 놓은 물체가 RULER_HEIGHTS_MM의 몇 번째인지 (0부터). 예: 2
CENTER_EDGE_OBJECT = 0

CAP = Path("captures")
FLOOR_KEYS = [("left_top", "왼쪽 위"), ("right_top", "오른쪽 위"), ("center", "가운데"), ("left_bottom", "왼쪽 아래"), ("right_bottom", "오른쪽 아래")]
FLOOR_NAMES = {f"{key}_mm": name for key, name in FLOOR_KEYS}
BREAK_CASES = ["sheet", "tilt", "noise", "holes", "floor_object", "flat_floor"]
EXPERIMENTS = "abcdefgh"
HEIGHT_WARN_MM = 5  # 높이 오차가 이보다 크면 다시 재라고 알린다 (통과 여부는 바꾸지 않는다)
# 장면 과제: 이름 → 놓은 개수 (stack, shadow, stand는 --ref 필요 여부도)
GAP_SCENES = {"gap0": 2, "gap10": 2, "gap15": 2, "gap20": 2}
STACK_SCENES = {"stack": (2, True), "shadow": (2, False), "stand": (1, True)}
LIGHT_SCENES = {"sheet_thin": 2, "sheet_thick": 2, "shine": 2}
missing = []


def check(label, ok, detail="", fail="없음", passed="통과"):
    """항목 하나를 출력하고, 통과가 아니면 남은 항목에 넣는다."""
    print(f"  {passed if ok else fail}  {label}{'  ' + detail if detail else ''}")
    if not ok:
        missing.append(label)


def num(value):
    """숫자(bool 제외, 유한한 값)면 float, 아니면 None."""
    if isinstance(value, bool):
        return None
    try:
        x = float(value)
    except (TypeError, ValueError):
        return None
    return x if math.isfinite(x) else None


def fmt(value, digits):
    """숫자면 소수 digits자리로, 아니면 -로 쓴다."""
    x = num(value)
    return "-" if x is None else f"{x:.{digits}f}"


def in_range(value, low, high):
    x = num(value)
    return x is not None and low <= x <= high


def check_ruler(label, value, low, high, unit, how):
    """손으로 넣는 값이 숫자로 들어 있고 low~high 안인지 본다. how는 값이 없을 때 할 일이다."""
    if num(value) is None:
        check(f"{label} ({low}~{high} {unit})", False, how)
    elif not in_range(value, low, high):
        check(f"{label} ({low}~{high} {unit})", False, f"{value}. {how}", "범위 밖")
    else:
        check(f"{label} ({low}~{high} {unit})", True, str(value))


def read_csv(path):
    """csv를 읽는다. 파일이 없거나 읽지 못하면 빈 목록."""
    try:
        with path.open(encoding="utf-8", newline="") as f:
            return list(csv.DictReader(f))
    except (OSError, ValueError, csv.Error):
        return []


def read_json(path):
    """json을 읽는다. 파일이 없거나 깨졌거나 사전이 아니면 빈 사전."""
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return {}
    return data if isinstance(data, dict) else {}


def practice_note(name, how):
    """없는 파일의 안내. captures/sample에만 있으면 연습 결과는 세지 않는다고 덧붙인다."""
    note = f"없다. {how}"
    if (CAP / "sample" / name).exists():
        note += ". captures/sample의 연습 결과는 세지 않는다. 명령 끝에 sample을 붙이지 않는다"
    return note


def check_file(name, how):
    """captures/<name>이 있는지 본다. how는 그 파일을 만드는 명령이다."""
    ok = (CAP / name).exists()
    check(f"captures/{name}", ok, "" if ok else practice_note(name, how))


def rulers_ready():
    """RULER_HEIGHTS_MM이 모두 숫자인지."""
    return isinstance(RULER_HEIGHTS_MM, (list, tuple)) and bool(RULER_HEIGHTS_MM) and all(in_range(r, 1, 500) for r in RULER_HEIGHTS_MM)


def scene_rows():
    """scene_runs.csv를 과제 이름으로 찾아 쓸 수 있게 한다."""
    return {r.get("task"): r for r in read_csv(CAP / "scene_runs.csv")}


def center_edge_ruler():
    """가운데·가장자리에 놓은 물체의 자로 잰 높이(mm). RULER_HEIGHTS_MM이나 CENTER_EDGE_OBJECT가 아직 맞지 않으면 None."""
    ok = isinstance(RULER_HEIGHTS_MM, (list, tuple)) and isinstance(CENTER_EDGE_OBJECT, int) and not isinstance(CENTER_EDGE_OBJECT, bool) and 0 <= CENTER_EDGE_OBJECT < len(RULER_HEIGHTS_MM)
    return num(RULER_HEIGHTS_MM[CENTER_EDGE_OBJECT]) if ok else None


def check_scene(task, need, ref_needed, how_shoot, observe=False):
    """장면 과제 한 줄: scene_runs.csv의 줄, 그림, 놓은 개수, --ref. observe가 True면 찾은 개수가 달라도 막지 않고 알린다."""
    row = scene_rows().get(task)
    command = f"python 1_capture_pair.py로 {how_shoot}을 찍고 python 7_scene_runs.py {task} {need}{' --ref 자로 잰 높이' if ref_needed else ''}"
    label = f"{task} (scene_runs.csv 줄, scene_{task}.png)"
    if row is None:
        sample = ". captures/sample의 연습 결과는 세지 않는다. 명령 끝에 sample을 붙이지 않는다" if (CAP / "sample" / "scene_runs.csv").exists() else ""
        check(label, False, f"scene_runs.csv에 {task} 줄이 없다. 다음을 실행한다: {command}{sample}")
        return
    expected, found = num(row.get("expected")), row.get("count")
    detail = f"놓은 {row.get('expected')}개 → 찾은 {found}개, D3 방식 {row.get('d3_count') or '-'}개, 높이 {row.get('heights_mm') or '-'} mm"
    if not (CAP / f"scene_{task}.png").exists():
        check(label, False, f"scene_{task}.png가 없다. 다음을 다시 실행한다: {command}")
    elif expected != need:
        check(label, False, f"{detail}. 명령에 준 개수: {row.get('expected')}. {task} 장면은 물체 {need}개를 놓는다. 다시 실행한다: python 7_scene_runs.py {task} {need}")
    elif ref_needed and num(row.get("ref_mm")) is None:
        check(label, False, f"{detail}. --ref가 없다. 세운·쌓은 높이를 자로 재서 python 7_scene_runs.py {task} {need} --ref 높이로 다시 실행한다")
    else:
        extra = f", 자 {row.get('ref_mm')} mm" if ref_needed else f", 빈 픽셀 아닌 칸 {row.get('valid_pct')}%"
        differ = observe and num(row.get("count")) != expected
        note = f". 관찰 장면이라 막지 않는다. captures/scene_{task}.png에서 어느 물체가 합쳐졌거나 사라졌는지 한 줄로 적어 둔다" if differ else ""
        check(label, True, detail + extra + note, passed="통과(개수 다름)" if differ else "통과")


def lab1():
    print("실습 1. 빈 작업대와 물체 장면 찍기")
    for name in ["camera_setting.json", "floor_depth.tiff", "scene_color.png", "scene_depth.tiff", "floor_points.json"]:
        check_file(name, "python 1_capture_pair.py를 실행한다")
    setting = read_json(CAP / "camera_setting.json")
    if setting:
        none = setting.get("source") == "D1 값 없음"
        detail = f"D1 폴더 {setting.get('source')}: 3D 노출 {setting.get('exposure_ms')} ms, 표면 평활화 {setting.get('surface_smoothing')}, D1 노이즈 σ {setting.get('sigma_mm')} mm"
        check("camera_setting.json에 찍은 설정", True, detail + (". D1 파일이 없어 카메라의 지금 설정으로 찍었다. D1_CHOSEN 폴더가 맞는지 강사에게 묻는다" if none else ""), passed="통과(D1 값 없음)" if none else "통과")
    points = read_json(CAP / "floor_points.json")
    how = "빈 픽셀이다. 강사에게 알려 카메라 각도를 맞추거나 무광 판을 깐 뒤 captures/floor_depth.tiff를 지우고 python 1_capture_pair.py를 다시 실행한다"
    depths = []
    for key, name in FLOOR_KEYS:
        value = points.get(f"{key}_mm")
        label = f"바닥 depth {name} (100~5000 mm)"
        if num(value) is None:
            check(label, False, "floor_points.json에 없다. python 1_capture_pair.py를 실행한다" if not points else how)
        else:
            check(label, in_range(value, 100, 5000), f"{value:.1f} mm", fail="범위 밖")
            depths.append(float(value))
    center = num(points.get("center_mm"))
    detail = ""
    if center is not None and num(TAPE_CENTER_MM) is not None:
        detail = f"가운데 depth − 줄자 {center - TAPE_CENTER_MM:+.1f} mm"
    check_ruler("TAPE_CENTER_MM", TAPE_CENTER_MM, 100, 5000, "mm", "submit.py 맨 위 TAPE_CENTER_MM에 줄자로 잰 카메라 앞면~작업대 가운데 거리를 넣는다")
    if detail:
        print(f"        {detail}")
    if len(depths) >= 2:
        print(f"        다섯 곳 중 가까운 곳과 먼 곳의 차이 {max(depths) - min(depths):.1f} mm (작업대가 카메라와 나란하지 않으면 커진다)")


def lab2():
    print("실습 2. 높이 맵 만들기")
    for name, how in [("height_vis.png", "python 2_height_map.py를 실행한다"), ("height_summary.json", "python 2_height_map.py를 실행한다"), ("clicks.csv", "python 2_height_map.py를 실행해 물체 윗면을 클릭한다")]:
        check_file(name, how)
    summary = read_json(CAP / "height_summary.json")
    floors = summary.get("floor_height_mm") if isinstance(summary.get("floor_height_mm"), dict) else {}
    values = {k: num(v) for k, v in floors.items()}
    empty = [k for k, v in values.items() if v is None]
    far = max((abs(v), k, v) for k, v in values.items() if v is not None) if any(v is not None for v in values.values()) else None
    noise = num(summary.get("floor_noise_p99_mm"))
    noise_text = "-" if noise is None else f"{noise:.2f} mm"
    ok = len(values) == 5 and not empty and far is not None and far[0] <= 50
    detail = f"0에서 가장 먼 곳 {FLOOR_NAMES.get(far[1], far[1])} {far[2]:.1f} mm, 바닥 노이즈 99% {noise_text}" if far else "height_summary.json에 바닥 높이가 없다. python 2_height_map.py를 실행한다"
    if empty:
        detail += f". 빈 픽셀인 곳 {', '.join(FLOOR_NAMES.get(k, k) for k in empty)}. 화면 끝·반사 때문이다. 강사에게 알린다"
    elif far and far[0] > 50:
        detail += ". 바닥 높이가 0에서 50 mm 넘게 벗어났다. 바닥을 다시 찍는다(floor_depth.tiff를 지우고 python 1_capture_pair.py)"
    check("바닥 높이 다섯 곳 (0에서 ±50 mm 안)", ok, detail)
    rulers = list(RULER_HEIGHTS_MM) if isinstance(RULER_HEIGHTS_MM, (list, tuple)) else []
    clicks = [h for h in (num(r.get("height_mm")) for r in read_csv(CAP / "clicks.csv")) if h is not None and h >= 5]
    picked = clicks[-len(rulers):] if rulers else []  # 다시 클릭했으면 마지막 클릭을 쓴다
    for i, ruler in enumerate(rulers):
        check_ruler(f"RULER_HEIGHTS_MM[{i}]", ruler, 1, 500, "mm", "submit.py 맨 위 RULER_HEIGHTS_MM에 자로 잰 물체 높이를 물체 표 순서대로 넣는다")
    if not rulers:
        check("RULER_HEIGHTS_MM에 물체 높이", False, "목록이 비었다. submit.py 맨 위 RULER_HEIGHTS_MM에 자로 잰 높이를 넣는다")
    for i in range(len(rulers)):
        label = f"#{i} 윗면 클릭 높이 (5 mm 이상)"
        if len(picked) < len(rulers) or i >= len(picked):
            check(label, False, f"윗면 클릭이 {len(clicks)}개다(물체 {len(rulers)}개 필요). python 2_height_map.py를 실행해 위쪽 물체부터 한 번씩 클릭한다. 연습(sample) 클릭은 세지 않는다")
            continue
        ruler, click = num(rulers[i]), picked[i]
        if ruler is None:
            check(label, True, f"높이 맵 {click:.1f} mm. 자로 잰 값이 없어 오차는 못 낸다")
            continue
        error = click - ruler
        big = abs(error) > HEIGHT_WARN_MM
        note = f". 오차가 {HEIGHT_WARN_MM} mm보다 크다. 클릭한 순서가 물체 표 순서와 같은지, 자로 잰 값이 맞는지 본다" if big else ""
        check(label, True, f"높이 맵 {click:.1f} mm, 자 {ruler} mm, 오차 {error:+.1f} mm{note}", passed="통과(오차 큼)" if big else "통과")


def lab3():
    print("실습 3. 물체 개수 맞추기")
    for name in ["mask.png", "mask_raw.png", "objects.png", "objects.json", "threshold_log.csv"]:
        check_file(name, "python 3_find_objects.py를 실행한다")
    check_ruler("PLACED_COUNT", PLACED_COUNT, 1, 50, "개", "submit.py 맨 위 PLACED_COUNT에 칠판에 적힌 놓은 물체 수를 넣는다")
    placed = num(PLACED_COUNT)
    objects = read_json(CAP / "objects.json").get("objects")
    found = len(objects) if isinstance(objects, list) else None
    if found is not None and placed is not None:
        same = found == placed
        check("objects.json의 찾은 개수 = 놓은 개수", same, f"찾은 {found}개, 놓은 {placed:.0f}개" + ("" if same else ". captures/mask_raw.png와 mask.png를 보고 3_find_objects.py 맨 위 H_MIN, MIN_AREA를 바꿔 python 3_find_objects.py를 다시 실행한다"))
    log = read_csv(CAP / "threshold_log.csv")
    if log:
        last = log[-1]
        print(f"        마지막 실행: H_MIN={last.get('h_min_mm')} mm, MIN_AREA={last.get('min_area_px')} px, 찾은 개수 {last.get('count')}개")
    for col, name, unit, step in (("h_min_mm", "H_MIN을", "mm", "5 → 3 → 2 → 1 mm"), ("min_area_px", "MIN_AREA를", "px", "100 → 300 → 500 px")):
        tried = sorted({x for x in (num(r.get(col)) for r in log) if x is not None})
        good = sorted({num(r.get(col)) for r in log if placed is not None and num(r.get("count")) == placed and num(r.get(col)) is not None})
        range_text = f", 개수가 맞은 값 {good[0]:g} ~ {good[-1]:g} {unit}" if good else ""
        fix = "" if len(tried) >= 2 else f". 3_find_objects.py 맨 위 {name} {step}처럼 바꿔 python 3_find_objects.py를 여러 번 실행한다"
        check(f"{name} 바꿔 본 것 2가지 이상", len(tried) >= 2, f"{len(tried)}가지{range_text}{fix}")
    if log and placed is not None:
        same = num(log[-1].get("count")) == placed
        check("threshold_log.csv 마지막 줄의 개수 = 놓은 개수", same, f"마지막 줄 {log[-1].get('count')}개" + ("" if same else ". H_MIN, MIN_AREA를 우리 조 값으로 정하고 python 3_find_objects.py를 한 번 더 실행한다"))
    check_file("mm_error.json", "python 5_mm_error.py를 실행한다")
    err = read_json(CAP / "mm_error.json")
    if err and err.get("practice"):
        check("mm_error.json은 실제 결과", False, "연습(sample) 결과다. sample을 붙이지 않고 python 5_mm_error.py를 실행한다")
    elif err:
        ready = rulers_ready() and (num(err.get("n")) or 0) >= len(RULER_HEIGHTS_MM)
        check("mm_error.json의 물체 행", ready, f"평균 절대 오차 {err.get('mean_abs_mm')} mm, 최대 {err.get('max_abs_mm')} mm" + ("" if ready else ". RULER_HEIGHTS_MM을 숫자로 채운 뒤 python 5_mm_error.py를 다시 실행한다"))
    log6 = {r.get("case"): r for r in read_csv(CAP / "failure_log.csv")}
    lack = [c for c in BREAK_CASES if c not in log6]
    sample_note = ". captures/sample의 연습 결과는 세지 않는다. 명령 끝에 sample을 붙이지 않는다" if (CAP / "sample" / "failure_log.csv").exists() else ""
    check("failure_log.csv의 고장 6가지", not lack, "먼저 달라진 단계: " + ", ".join(f"{c} {log6[c].get('first_stage')}" for c in BREAK_CASES if c in log6) if not lack else f"{', '.join(lack)} 줄이 없다. python 6_break_one.py all을 실행한다{sample_note}")
    lack = [c for c in BREAK_CASES if not (CAP / f"break_{c}_mask.png").exists()]
    check("break_<이름>_mask.png 6장", not lack, "" if not lack else f"{', '.join(lack)} 그림이 없다. python 6_break_one.py all을 실행한다")
    check_file("break_blind_mask.png", "python 6_break_one.py blind를 실행한다")
    guess = ""
    try:
        guess = (CAP / "blind_guess.txt").read_text(encoding="utf-8").strip()
    except OSError:
        pass
    ok = "맞음" in guess or "틀림" in guess
    check("captures/blind_guess.txt (고장 맞히기)", ok, guess if ok else "없다. python 6_break_one.py blind로 문제를 낸 뒤 python 6_break_one.py guess <고장 이름>으로 답한다")


def lab4():
    print("실습 4. 물체 표와 실제 비교")
    for name in ("center", "edge"):
        path = CAP / f"objects_{name}.json"
        found = read_json(path).get("objects")
        how = f"물체 하나만 {'가운데' if name == 'center' else '가장자리'}에 놓고 python 1_capture_pair.py로 장면을 찍은 뒤 python 3_find_objects.py {name}을 실행한다"
        if not path.exists():
            check(f"captures/objects_{name}.json", False, practice_note(path.name, how))
        elif isinstance(found, list) and len(found) == 1 and isinstance(found[0], dict):
            o = found[0]
            detail = f"높이 {fmt(o.get('height_mm'), 1)} mm, 각도 {fmt(o.get('angle_deg'), 1)}°, 면적 {fmt(o.get('area_px'), 0)} px"
            ruler, height = center_edge_ruler(), num(o.get("height_mm"))
            big = False
            if ruler is None or height is None:
                detail += ". 자로 잰 값(RULER_HEIGHTS_MM[CENTER_EDGE_OBJECT])이 없어 오차는 못 낸다"
            else:
                big = abs(height - ruler) > HEIGHT_WARN_MM
                detail += f", 자 {ruler:g} mm, 오차 {height - ruler:+.1f} mm"
                if big:
                    detail += f". 오차가 {HEIGHT_WARN_MM} mm보다 크다. CENTER_EDGE_OBJECT({CENTER_EDGE_OBJECT})가 놓은 물체의 번호가 맞는지, 자로 잰 값이 맞는지, 가장자리에서 depth가 비지 않았는지 본다"
            check(f"captures/objects_{name}.json (물체 1개)", True, detail, passed="통과(오차 큼)" if big else "통과")
        else:
            check(f"captures/objects_{name}.json (물체 1개)", False, f"물체가 {len(found) if isinstance(found, list) else '?'}개다. {how}", "범위 밖")
    for task, need in GAP_SCENES.items():
        check_scene(task, need, False, f"틈 {task.removeprefix('gap')} mm로 놓은 장면")
    for task, (need, ref_needed) in STACK_SCENES.items():
        check_scene(task, need, ref_needed, {"stack": "쌓은 장면", "shadow": "높은 물체 옆에 낮은 물체를 놓은 장면", "stand": "물체를 세운 장면"}[task])
    err = read_json(CAP / "mm_error.json")
    rows = {r.get("name") for r in err.get("rows", []) if isinstance(r, dict)} if isinstance(err.get("rows"), list) else set()
    scene = {r.get("name") for r in err.get("scene_rows", []) if isinstance(r, dict)} if isinstance(err.get("scene_rows"), list) else set()
    lack = [n for n in ("center", "edge") if n not in rows] + [n for n in ("stack", "stand") if n not in scene]
    index_ok = isinstance(CENTER_EDGE_OBJECT, int) and not isinstance(CENTER_EDGE_OBJECT, bool) and 0 <= CENTER_EDGE_OBJECT < len(RULER_HEIGHTS_MM)
    detail = "center, edge, stack, stand 행이 들어 있다" if not lack else f"{', '.join(lack)} 행이 없다. 위 항목을 먼저 통과한 뒤 python 5_mm_error.py를 다시 실행한다"
    if not index_ok:
        detail = f"CENTER_EDGE_OBJECT가 {CENTER_EDGE_OBJECT}다. submit.py 맨 위 CENTER_EDGE_OBJECT에 가운데·가장자리에 놓은 물체가 RULER_HEIGHTS_MM의 몇 번째인지(0부터)를 넣는다"
    check("mm_error.json에 center, edge, stack, stand 행", not lack and index_ok, detail, fail="범위 밖" if lack == [] and not index_ok else "없음")


def lab5():
    print("실습 5. 확인 실험")
    experiments = {r.get("experiment"): r for r in read_csv(CAP / "live_log.csv")}  # 같은 실험을 다시 했으면 마지막 줄
    for letter in EXPERIMENTS:
        r = experiments.get(letter)
        has_png = (CAP / f"live_{letter}.png").exists()
        if r and has_png:
            check(f"실험 {letter} (live_{letter}.png, live_log.csv)", True, f"{r.get('count')}개, H_MIN={r.get('h_min_mm')} mm, 각도 {r.get('angles_deg') or '-'}")
        else:
            lack = "live_log.csv에 줄이" if not r else f"live_{letter}.png가"
            check(f"실험 {letter} (live_{letter}.png, live_log.csv)", False, f"{lack} 없다. python 4_live_find.py에서 실험을 하고 {letter} 키를 누른다")
    fails = sorted(CAP.glob("live_[0-9][0-9][0-9].png"))
    check("잘못 찾은 화면 live_000.png 이상 1장", bool(fails), f"{len(fails)}장" if fails else "없다. python 4_live_find.py에서 물체를 잘못 찾은 화면에 s 키를 눌러 저장한다")
    for task, need in LIGHT_SCENES.items():
        check_scene(task, need, False, {"sheet_thin": "얇은 판을 깔고 물체를 올린 장면", "sheet_thick": "두꺼운 판을 깔고 물체를 올린 장면", "shine": "반짝이는 물체에 조명을 비춘 장면"}[task])
    placed = num(PLACED_COUNT)
    if placed is None:
        check("many (scene_runs.csv 줄, scene_many.png)", False, "PLACED_COUNT가 없어 놓을 개수를 모른다. submit.py 맨 위 PLACED_COUNT에 놓은 물체 수를 넣는다")
    else:
        check_scene("many", int(placed) + 2, False, f"물체를 {int(placed) + 2}개 놓은 장면", observe=True)


if __name__ == "__main__":
    if not Path("submit.py").exists():
        raise SystemExit("터미널이 code/D2 폴더가 아닙니다. cd code/D2로 옮긴 뒤 다시 실행하세요.")
    lab1()
    lab2()
    lab3()
    lab4()
    lab5()
    print("모두 통과" if not missing else f"남은 항목 {len(missing)}개")
