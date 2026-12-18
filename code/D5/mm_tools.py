"""D5 — 사진 속 (u, v)와 Z(mm)를 카메라 기준 mm로 바꾸는 도구. 4_mm_error.py와 8_repeat_std.py가 쓴다. 고치지 않는다.

X = (u - cx) * Z / fx,  Y = (v - cy) * Z / fy  (D1 t09, D6 t01과 같은 식)
내부 파라미터는 code/D5/intrinsics.json에서 읽는다. 없으면 ../D6/intrinsics.json을 읽는다.
이 파일은 D6 python 1_save_intrinsics.py가 실습실 카메라에서 읽어 저장한다(D6 폴더에서 실행하면 D5가 그 파일을 읽는다. 복사하지 않아도 된다).
연습은 연습 값(fx = fy = 1811.6 px는 NANO-GL 실측 초점거리, cx = 640, cy = 512는 사진 가운데로 가정한 값)을 쓴다.
"""

import json
from pathlib import Path

PRACTICE_K = {"fx": 1811.6, "fy": 1811.6, "cx": 640.0, "cy": 512.0}
K_FILES = (Path("intrinsics.json"), Path("../D6/intrinsics.json"))


def load_k(practice: bool) -> dict:
    """내부 파라미터 fx, fy, cx, cy (px). practice면 연습 값."""
    if practice:
        return dict(PRACTICE_K)
    path = next((p for p in K_FILES if p.exists()), None)
    if path is None:
        raise SystemExit("intrinsics.json이 없습니다. code/D6에서 python 1_save_intrinsics.py를 실행하세요. D5는 ../D6/intrinsics.json을 읽습니다.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("practice") is True:
        raise SystemExit(f"{path.as_posix()}는 연습 값입니다. 실습실 카메라에서 읽은 intrinsics.json을 쓰세요.")
    if any(not data.get(key, 0) > 0 for key in PRACTICE_K):
        raise SystemExit(f"{path.as_posix()}의 fx, fy, cx, cy가 비어 있거나 0 이하입니다.")
    return {key: float(data[key]) for key in PRACTICE_K}


def to_mm(u: float, v: float, z: float, k: dict) -> tuple[float, float]:
    """사진 위치 (u, v) px와 Z mm를 카메라 기준 (X, Y) mm로 바꾼다."""
    return (u - k["cx"]) * z / k["fx"], (v - k["cy"]) * z / k["fy"]
