"""D6 — 로봇과 카메라 없이 연습할 때 쓸 파일 3개를 만든다. 실습실 장비의 값이 아니다.

  intrinsics.json   내부 파라미터 (fx, fy, cx, cy)
  T_tool_cam.json   카메라 → 끝단 4×4 행렬 (mm). 손-눈 보정 결과 자리. 카메라가 끝단보다 70 mm 위, 옆으로 60 mm에 달려 있다
  robot.json        안전값 (최저 허용 높이, 작업 범위, 속도 상한, 제한 시간)과 끝단 자세. 홈 포즈는 비어 있다
세 파일 모두 "practice": true가 붙는다. 이 값으로는 실습실 로봇을 움직이지 않는다(3_move_above.py가 거부한다).
다음에 1_save_home.py를 실행하면 연습 로봇의 홈 포즈가 robot.json에 들어가고 T_base_cam.json이 생긴다
(카메라가 작업대 위 355 mm에서 아래를 본다). D5 0_make_sample.py 연습 장면에서 나온 target.json과 함께 쓴다.
실행: python 0_make_sample.py
실습실 값으로 만든 파일("practice"가 없거나 false)이 이미 있으면 덮어쓰지 않는다.
"""

import json
from pathlib import Path

PRACTICE = {
    "intrinsics.json": {"practice": True, "fx": 1811.6, "fy": 1811.6, "cx": 640.0, "cy": 512.0},
    "T_tool_cam.json": {
        "practice": True,
        "T_tool_cam": [
            [0.0, -1.0, 0.0, 0.0],
            [1.0, 0.0, 0.0, 60.0],
            [0.0, 0.0, 1.0, -70.0],
            [0.0, 0.0, 0.0, 1.0],
        ],
    },
    "robot.json": {
        "practice": True,
        "ip": None,
        "z_min_mm": 30.0,
        "workspace_mm": {"x": [250.0, 750.0], "y": [-350.0, 350.0], "z": [30.0, 400.0]},
        "speed_max_mm_s": 100.0,
        "timeout_s": 60.0,
        "tool_rotation_deg": [180.0, 0.0, 0.0],
        "home_joints_deg": None,
        "home_tool_pose": None,
        "tool_offset_mm": 0.0,
    },
}


def main() -> None:
    if not Path("0_make_sample.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    for name, data in PRACTICE.items():
        path = Path(name)
        if path.exists() and json.loads(path.read_text(encoding="utf-8")).get("practice") is not True:
            print(f"그대로 둠: {name} (실습실 값 파일)")
            continue
        path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print("연습 파일 저장:", name)


if __name__ == "__main__":
    main()
