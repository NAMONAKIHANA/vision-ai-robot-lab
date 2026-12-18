"""D6 실습 1 — 지금 로봇 자세를 홈 포즈로 robot.json에 저장한다.

홈 포즈 = 사진을 찍을 때 로봇이 비켜 서 있는 자세. 카메라는 작업대 위에 고정돼 있어 로봇이 움직여도 카메라는 움직이지 않는다.
그래서 T_base_cam은 홈 포즈와 상관없다. 다만 로봇 팔이 카메라 시야에 들어오면 사진과 depth에 팔이 찍힌다.
강사가 펜던트로 팔이 화면에 보이지 않고 작업대 물체와 떨어진 자세를 잡아 두었다(D1 화면으로 확인). 이동은 늘 이 자세에서 시작하고 끝난다.
T_base_cam.json은 이 코드가 만들지 않는다. 강사가 카메라 보정으로 만든 파일을 받아 쓴다.

실행: python 1_save_home.py         연습 로봇이 서 있는 자세로 저장
      python 1_save_home.py real    실습실 로봇 (상태만 읽는다. 로봇은 움직이지 않고 펜던트 스크립트도 필요 없다)
필요: robot.json (연습이면 0_make_sample.py가 만든다. 실습실이면 강사에게 받아 둔다)
결과: robot.json의 home_joints_deg, home_tool_pose
연습 실행(인자 없음)은 실습실 값 파일(practice가 false인 robot.json)을 덮어쓰지 않는다. 화면에 읽은 값만 보여 준다.
"""

import json
import math
import sys
from pathlib import Path

import numpy as np

import robot_io


def pose_matrix(pose: robot_io.Pose) -> np.ndarray:
    """끝단 위치·자세 → 4×4 T_base_tool. 자세는 베이스 X, Y, Z축 차례로 rx, ry, rz만큼 돈다(R = Rz @ Ry @ Rx). D9 calib.py가 보정 계산에 쓴다."""
    rx, ry, rz = (math.radians(a) for a in pose.rotation_deg)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    r_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    r_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    r_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    t = np.eye(4)
    t[:3, :3] = r_z @ r_y @ r_x
    t[:3, 3] = (pose.x_mm, pose.y_mm, pose.z_mm)
    return t


def save_home(real: bool, limits: robot_io.Limits, joints: tuple[float, ...], pose: robot_io.Pose) -> None:
    """robot.json에 홈 포즈를 저장한다. 연습 실행은 실습실 값 파일(practice가 true가 아닌 것)을 덮지 않는다."""
    robot_path = robot_io.ROBOT_PATH
    data = json.loads(robot_path.read_text(encoding="utf-8"))
    if not real and data.get("practice") is not True:
        print(f"저장하지 않음: {robot_path.as_posix()} (실습실 값 파일입니다. 연습 자세의 값으로 덮지 않습니다. 실습실 로봇에서 저장하려면 python 1_save_home.py real)")
        return
    if limits.home_joints_deg is not None and max(abs(a - b) for a, b in zip(joints, limits.home_joints_deg)) > robot_io.HOME_TOL_DEG:
        print("홈 포즈가 바뀌었습니다. 새 자세에서 로봇 팔이 사진에 찍히지 않는지 D1 화면으로 확인하세요.")
    data["home_joints_deg"] = [round(a, 3) for a in joints]
    data["home_tool_pose"] = [round(a, 2) for a in (pose.x_mm, pose.y_mm, pose.z_mm, *pose.rotation_deg)]
    robot_path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
    print(f"저장: {robot_path.as_posix()} (home_joints_deg, home_tool_pose)")


def main() -> None:
    if sys.argv[1:] not in ([], ["real"]):
        raise SystemExit(f"모드는 소문자 real만 쓴다. '{' '.join(sys.argv[1:])}'는 쓸 수 없다. 연습은 python 1_save_home.py, 실습실은 python 1_save_home.py real")
    real = sys.argv[1:] == ["real"]
    if not Path("1_save_home.py").exists():
        raise SystemExit("터미널이 code/D6 폴더가 아닙니다. cd code/D6로 옮긴 뒤 다시 실행하세요.")
    limits = robot_io.load_limits()
    pose, joints = robot_io.read_now(real, limits)
    print(f"지금 끝단: X {pose.x_mm:.1f}  Y {pose.y_mm:.1f}  Z {pose.z_mm:.1f} mm  자세 ({', '.join(f'{a:.1f}' for a in pose.rotation_deg)})°")
    print(f"지금 관절: ({', '.join(f'{a:.1f}' for a in joints)})°")
    save_home(real, limits, joints, pose)


if __name__ == "__main__":
    main()
