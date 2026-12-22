"""D6 t03 — 내부 파라미터를 쓰기 전에 값을 검사한다. 2_to_base.py load_intrinsics의 검사 줄과 같다.

실행: python t03_intrinsics_check.py
"""

OK = {"fx": 1811.6, "fy": 1811.6, "cx": 640.0, "cy": 512.0}
cases = {
    "정상": OK,
    "fx가 0": {**OK, "fx": 0.0},
    "cy가 비었음": {**OK, "cy": None},
}


def usable(k: dict) -> bool:
    for key in ("fx", "fy", "cx", "cy"):
        # TODO(빈칸): 숫자가 아니거나 0 이하이면 True. k[key]가 0 이하인지 묻는다.
        if not isinstance(k.get(key), (int, float)) or k[key] <= 0:
            return False
    return True


for name, k in cases.items():
    print(f"{name}: {usable(k)}")
