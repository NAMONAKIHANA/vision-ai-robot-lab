"""D6 실습 1, 2 — D5 target.json의 (u, v, Z)를 로봇 베이스 좌표(mm)로 바꿔 base_target.json에 저장한다.

  픽셀 (u, v) + depth Z  →  카메라 좌표 (X, Y, Z)  →  로봇 베이스 좌표 (X, Y, Z)
        내부 파라미터 fx, fy, cx, cy            extrinsic T_base_cam (4×4)
실행: python 2_to_base.py      (code/D6가 code/D5 옆에 있어야 한다)
연습: python 2_to_base.py sample   (D5 python 2_pick_target.py sample이 captures/sample에 쓴 연습 target.json을 읽는다. 결과 base_target.json은 연습 파일(practice true)이 된다)
필요: ../D5/target.json, intrinsics.json, T_base_cam.json
      연습이면 0_make_sample.py가 intrinsics.json을, 이어서 1_save_home.py가 T_base_cam.json을 만든다.
      실습실이면 1_save_intrinsics.py와 1_save_home.py real(홈 포즈에서 T_tool_cam으로 계산)이 만든다.
결과: base_target.json  (z_mm는 물체 윗면 중심의 베이스 Z. 끝단은 이보다 위에 세운다)
      image_angle_deg는 사진 속 긴 변 각도(D5 값 그대로), yaw_base_deg는 같은 긴 변을 베이스 X축에서 잰 각도(−90 초과 90 이하, °)다.
      yaw_base_deg는 긴 변 위 두 점을 위치와 똑같이 베이스 좌표로 바꾼 뒤 atan2(ΔY, ΔX)로 구한다. 사진 각도가 없으면 null이다.
      captures/base_log.csv  (실행할 때마다 한 줄씩 덧붙는다. 검산에 쓴다)
target.json이 없으면 지난 base_target.json을 지우고 종료 코드 1로 멈춘다.
"""

import csv
import json
import math
import sys
from pathlib import Path

import numpy as np

PRACTICE_TARGET = len(sys.argv) > 1 and sys.argv[1] == "sample"  # D5 연습 장면의 target.json. 실습실 intrinsics.json, T_base_cam.json과 함께 써도 연습 결과로 남는다
TARGET_PATH = Path("../D5/captures/sample/target.json") if PRACTICE_TARGET else Path("../D5/target.json")
INTRINSICS_PATH = Path("intrinsics.json")
EXTRINSIC_PATH = Path("T_base_cam.json")
BASE_PATH = Path("base_target.json")
LOG_PATH = Path("captures") / "base_log.csv"
AXIS_HALF_PX = 50.0  # 긴 변 방향으로 물체 중심에서 양쪽으로 잡는 점의 거리(px). 두 점이 100 px 떨어진다


def read_json(path: Path, how: str) -> dict:
    if not path.exists():
        raise SystemExit(f"{path.as_posix()}이 없습니다. {how}")
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        raise SystemExit(f"{path.as_posix()}이 깨져 있습니다. 파일을 지운 뒤 이 파일을 만드는 단계를 다시 실행하세요: {how}") from None


def load_intrinsics(path: Path = INTRINSICS_PATH) -> dict:
    """내부 파라미터 fx, fy, cx, cy (px)."""
    k = read_json(path, "연습이면 0_make_sample.py, 카메라면 1_save_intrinsics.py를 실행하세요.")
    for key in ("fx", "fy", "cx", "cy"):
        if not isinstance(k.get(key), (int, float)) or k[key] <= 0:
            raise SystemExit(f"intrinsics.json의 {key}가 비어 있거나 0 이하입니다.")
    return k


def load_extrinsic(path: Path = EXTRINSIC_PATH) -> tuple[np.ndarray, bool]:
    """카메라 → 로봇 베이스 4×4 행렬(이동 성분 mm)과 연습 파일 여부.

    T_base_cam.json은 1_save_home.py가 만든다(T_base_tool(홈 포즈) @ T_tool_cam). 파일 모양이 다르면 이 함수만 고친다.
    """
    data = read_json(path, "code/D6 폴더에서 python 1_save_home.py를 실행하세요(연습이면 python 0_make_sample.py 다음에, 실습실이면 python 1_save_home.py real).")
    t = np.array(data.get("T_base_cam"), dtype=float)
    if t.shape != (4, 4) or not np.allclose(t[3], [0, 0, 0, 1]):
        raise SystemExit("T_base_cam은 4×4 행렬이고 마지막 줄이 [0, 0, 0, 1]이어야 합니다.")
    r = t[:3, :3]
    if not np.allclose(r @ r.T, np.eye(3), atol=1e-3) or not np.isclose(np.linalg.det(r), 1.0, atol=1e-3):
        raise SystemExit("T_base_cam의 방향 R(왼쪽 위 3×3)이 회전 행렬이 아닙니다. 숫자를 잘못 옮겼는지, T_tool_cam.json이 맞는지 확인하세요.")
    if np.abs(t[:3, 3]).max() < 10:
        raise SystemExit("T_base_cam의 이동 성분이 모두 10보다 작습니다. 단위가 m이거나 손으로 고친 파일입니다. 손으로 고치지 말고 python 1_save_home.py를 다시 실행하세요.")
    return t, data.get("practice") is True


def pixel_to_camera(u: float, v: float, z: float, k: dict) -> np.ndarray:
    """픽셀 (u, v)와 depth Z(mm) → 카메라 좌표 (X, Y, Z) mm."""
    x = (u - k["cx"]) * z / k["fx"]
    # TODO(빈칸 1): 위 줄과 같은 방식으로 세로 방향 Y를 쓴다 (v, k["cy"], k["fy"]).
    y = ____
    return np.array([x, y, z])


def camera_to_base(t_base_cam: np.ndarray, p_cam: np.ndarray) -> np.ndarray:
    """카메라 좌표 → 로봇 베이스 좌표. 4×4 행렬에 곱하려고 끝에 1을 붙인다."""
    p = np.append(p_cam, 1.0)  # (X, Y, Z, 1)
    # TODO(빈칸 2): t05와 같은 줄이다(변수 이름만 T에서 t_base_cam으로 다르다). 4×4 행렬 t_base_cam과 p를 곱한 결과(@)에서 앞 3개만 남긴다.
    # M @ v는 4×4 행렬 M과 길이 4 배열 v의 곱이고 길이 4 배열을 돌려준다. 배열 a의 앞 n개는 a[:n]이다. 예: (M @ v)[:2].
    p_base = ____
    return p_base


def fold_half_turn(deg: float) -> float:
    """직사각형은 180° 돌려도 같은 모양이라 각도를 (−90, 90]로 접는다."""
    deg = (deg + 180.0) % 360.0 - 180.0  # [−180, 180)
    if deg <= -90.0:
        deg += 180.0
    elif deg > 90.0:
        deg -= 180.0
    return deg


def long_axis_yaw_base(target: dict, k: dict, t_base_cam: np.ndarray) -> float | None:
    """사진 속 긴 변 각도를 베이스 XY 평면의 각도로 바꾼다. 사진 각도가 없으면 None.

    사진 각도는 u(오른쪽)에서 v(아래쪽)로 잰다. 긴 변 위 두 점(중심 ± 방향 × AXIS_HALF_PX)을
    위치와 같은 방법(픽셀 → 카메라 → 베이스, 같은 Z)으로 바꾸면 베이스에서의 방향 벡터가 나온다.
    """
    angle = target.get("angle_deg")
    if angle is None:
        return None
    du, dv = math.cos(math.radians(angle)) * AXIS_HALF_PX, math.sin(math.radians(angle)) * AXIS_HALF_PX
    ends = [camera_to_base(t_base_cam, pixel_to_camera(target["u"] + s * du, target["v"] + s * dv, target["z_mm"], k)) for s in (-1, 1)]
    dx, dy = ends[1][0] - ends[0][0], ends[1][1] - ends[0][1]
    return fold_half_turn(math.degrees(math.atan2(dy, dx)))


def append_log(result: dict) -> None:
    """계산한 베이스 좌표를 base_log.csv 끝에 한 줄 덧붙인다."""
    LOG_PATH.parent.mkdir(exist_ok=True)
    new_file = not LOG_PATH.exists()
    with LOG_PATH.open("a", encoding="utf-8", newline="") as f:
        if new_file:
            f.write("name,x_mm,y_mm,z_mm,practice\n")
        f.write(f"{result['name']},{result['x_mm']},{result['y_mm']},{result['z_mm']},{result['practice']}\n")


def show_check_moves() -> None:
    """검산: base_log.csv의 실습실 값 마지막 세 줄에서 이어진 두 줄의 차이(옮긴 뒤 − 옮기기 전). 연습 파일 줄은 세지 않는다."""
    if not LOG_PATH.exists():
        return
    with LOG_PATH.open(encoding="utf-8", newline="") as f:
        rows = [r for r in csv.DictReader(f) if r["practice"] == "False"]
    if len(rows) < 3:
        return
    print("검산(base_log.csv 실습실 값 마지막 세 줄: 옮기기 전, +X 50 mm, +Y 50 mm일 때)")
    for name, a, b in (("+X로 옮김", rows[-3], rows[-2]), ("+Y로 옮김", rows[-2], rows[-1])):
        print(f"  {name}: ΔX {float(b['x_mm']) - float(a['x_mm']):+.1f} mm  ΔY {float(b['y_mm']) - float(a['y_mm']):+.1f} mm")


def main() -> None:
    BASE_PATH.unlink(missing_ok=True)  # 이번에 못 바꾸면 지난 결과가 남지 않게 먼저 지운다
    how = "code/D5 폴더에서 python 0_make_sample.py 번호, python 2_pick_target.py sample을 먼저 실행하세요. code/D5에 model.pt가 있어야 합니다(없으면 강사에게 받으세요)." if PRACTICE_TARGET else "터미널이 code/D6 폴더인지 먼저 확인하세요(cd code/D6). 폴더가 맞으면 code/D5 폴더에서 python 2_pick_target.py를 먼저 실행하세요. 연습이면 code/D5에서 python 0_make_sample.py 번호, python 2_pick_target.py sample을 실행한 뒤 python 2_to_base.py sample로 실행합니다(code/D5에 model.pt가 있어야 합니다. 없으면 강사에게 받으세요). 목표 물체가 없으면 만들어지지 않습니다."
    target = read_json(TARGET_PATH, how)
    k = load_intrinsics()
    t_base_cam, practice_ext = load_extrinsic()
    practice_files = [name for name, is_practice in (("intrinsics.json", k.get("practice") is True),
                                                     ("T_base_cam.json", practice_ext),
                                                     ("D5 연습 장면 target.json", PRACTICE_TARGET)) if is_practice]
    practice = bool(practice_files)
    print(f"목표 물체: {target['name']}  u {target['u']}  v {target['v']}  Z {target['z_mm']} mm  사진 각도 {target.get('angle_deg')}°")
    if practice:
        print(f"연습 파일로 계산합니다({', '.join(practice_files)}). 실습실 로봇에는 쓰지 않습니다.")

    p_cam = pixel_to_camera(target["u"], target["v"], target["z_mm"], k)
    print(f"카메라 좌표 (mm): X {p_cam[0]:7.1f}  Y {p_cam[1]:7.1f}  Z {p_cam[2]:7.1f}")
    p_base = camera_to_base(t_base_cam, p_cam)
    print(f"베이스 좌표 (mm): X {p_base[0]:7.1f}  Y {p_base[1]:7.1f}  Z {p_base[2]:7.1f}")

    yaw = long_axis_yaw_base(target, k, t_base_cam)
    print("베이스 각도(긴 변, 베이스 X축에서): " + ("없음(사진 각도가 없다)" if yaw is None else f"{yaw:.1f}° (−90 초과 90 이하)"))

    result = {
        "name": target["name"],
        "x_mm": round(float(p_base[0]), 1),
        "y_mm": round(float(p_base[1]), 1),
        "z_mm": round(float(p_base[2]), 1),
        "image_angle_deg": target.get("angle_deg"),
        "yaw_base_deg": None if yaw is None else round(yaw, 1),
        "camera_mm": [round(float(a), 1) for a in p_cam],
        "practice": practice,
    }
    BASE_PATH.write_text(json.dumps(result, ensure_ascii=False, indent=2), encoding="utf-8")
    append_log(result)
    show_check_moves()
    print("저장:", BASE_PATH.as_posix())


if __name__ == "__main__":
    main()
