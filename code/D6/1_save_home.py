"""D6 실습 1 — 지금 로봇 자세를 홈 포즈로 robot.json에 저장한다.

홈 포즈 = 사진을 찍을 때 로봇이 비켜 서 있는 자세. 카메라는 작업대 위에 고정돼 있어 로봇이 움직여도 카메라는 움직이지 않는다.
그래서 T_base_cam은 홈 포즈와 상관없다. 다만 로봇 팔이 카메라 시야에 들어오면 사진과 depth에 팔이 찍힌다.
강사가 펜던트로 팔이 화면에 보이지 않고 작업대 물체와 떨어진 자세를 잡아 두었다(D1 화면으로 확인). 이동은 늘 이 자세에서 시작하고 끝난다.
고정 카메라의 T_base_cam.json은 이 코드가 만들지 않는다. 강사가 카메라 보정으로 만든 파일을 받아 쓴다.
고정 카메라 설치 전(카메라가 로봇 손목에 달려 있을 때, eye-in-hand)에는 강사에게 받은 T_tool_cam.json을 code/D6에 두고 real로 실행한다.
그러면 T_base_cam = T_base_tool(홈 포즈) @ T_tool_cam을 계산해 T_base_cam.json도 만든다("setup": "eye_in_hand"). 이때 홈 포즈는 사진을 찍는 자세이고 끝단이 수직으로 아래를 봐야 한다.
고정 카메라를 설치하면 T_tool_cam.json을 지우고, 강사에게 새 T_base_cam.json을 받아 실습 1부터 다시 한다.

실행: python 1_save_home.py         연습 로봇이 서 있는 자세로 저장
      python 1_save_home.py real    실습실 로봇 (상태만 읽는다. 로봇은 움직이지 않고 펜던트 스크립트도 필요 없다)
필요: robot.json (연습이면 0_make_sample.py가 만든다. 실습실이면 강사에게 받아 둔다)
결과: robot.json의 home_joints_deg, home_tool_pose. T_tool_cam.json이 있고 real이면 T_base_cam.json도
연습 실행(인자 없음)은 실습실 값 파일(practice가 false인 robot.json)을 덮어쓰지 않는다. 화면에 읽은 값만 보여 준다.
"""

import json
import math
import sys
from datetime import date
from pathlib import Path

import numpy as np

import robot_io

TOOL_CAM_PATH = Path("T_tool_cam.json")  # 있으면 카메라가 손목에 달린 것으로 보고 real 실행에서 T_base_cam.json도 만든다
EXTRINSIC_PATH = Path("T_base_cam.json")
VERTICAL_TOL_DEG = 2.0  # 끝단 Z축이 바로 아래(−Z)에서 이 각도 안이면 수직으로 본다
TOOL_CAM_MIN_MM = 10.0  # 카메라는 끝단에서 이보다 멀리 달려 있다. 이동 성분이 모두 이보다 작으면 m 단위로 적힌 것으로 본다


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


def load_tool_cam() -> np.ndarray:
    data = json.loads(TOOL_CAM_PATH.read_text(encoding="utf-8"))
    if data.get("practice") is not False:
        raise SystemExit("T_tool_cam.json이 연습 파일입니다. 강사에게 실습실 손-눈 보정 결과를 받으세요.")
    t = np.array(data.get("T_tool_cam"), dtype=float)
    if t.shape != (4, 4) or not np.allclose(t[3], [0, 0, 0, 1]):
        raise SystemExit("T_tool_cam은 4×4 행렬이고 마지막 줄이 [0, 0, 0, 1]이어야 합니다.")
    if not np.allclose(t[:3, :3] @ t[:3, :3].T, np.eye(3), atol=1e-3) or not np.isclose(np.linalg.det(t[:3, :3]), 1.0, atol=1e-3):
        raise SystemExit("T_tool_cam의 방향 R(왼쪽 위 3×3)이 회전 행렬이 아닙니다.")
    if np.abs(t[:3, 3]).max() < TOOL_CAM_MIN_MM:
        raise SystemExit(f"T_tool_cam의 이동 성분이 모두 {TOOL_CAM_MIN_MM:.0f}보다 작습니다. m 단위로 보입니다. 이동 성분이 mm인 T_tool_cam.json을 강사에게 받으세요. 저장하지 않았습니다.")
    return t


def wrist_extrinsic(pose: robot_io.Pose) -> np.ndarray | None:
    """손목 카메라의 T_base_cam = T_base_tool(홈 포즈) @ T_tool_cam. 고정 카메라 보정 파일이 이미 있으면 None(덮지 않는다)."""
    old = json.loads(EXTRINSIC_PATH.read_text(encoding="utf-8")) if EXTRINSIC_PATH.exists() else {}
    if old.get("practice") is False and old.get("setup") == "eye_to_hand":
        print("T_base_cam.json을 만들지 않음: 고정 카메라 보정 파일이 이미 있습니다. 카메라를 고정했으면 T_tool_cam.json을 지우세요.")
        return None
    t_base_tool = pose_matrix(pose)
    tilt = math.degrees(math.acos(max(-1.0, min(1.0, -t_base_tool[2, 2]))))  # 끝단 Z축과 바로 아래(−Z) 사이 각도
    if tilt > VERTICAL_TOL_DEG:
        raise SystemExit(f"끝단이 수직에서 {tilt:.1f}° 기울어 있습니다(허용 {VERTICAL_TOL_DEG:.0f}°). 강사가 펜던트로 rx 180, ry 0에 맞춘 뒤 다시 실행하세요. 저장하지 않았습니다.")
    t_base_cam = np.round(t_base_tool @ load_tool_cam(), 6) + 0.0  # + 0.0은 -0.0을 0.0으로 바꾼다
    print(f"손목 카메라: T_base_cam = T_base_tool(홈) @ T_tool_cam. 카메라 위치(베이스) X {t_base_cam[0, 3]:.1f}  Y {t_base_cam[1, 3]:.1f}  Z {t_base_cam[2, 3]:.1f} mm")
    return t_base_cam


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
    t_base_cam = wrist_extrinsic(pose) if real and TOOL_CAM_PATH.exists() else None
    save_home(real, limits, joints, pose)
    if t_base_cam is not None:
        EXTRINSIC_PATH.write_text(json.dumps({"practice": False, "setup": "eye_in_hand", "date": date.today().isoformat(), "T_base_cam": t_base_cam.tolist()}, indent=2), encoding="utf-8")
        print("저장: T_base_cam.json (손목 카메라, setup eye_in_hand). 고정 카메라를 설치하면 새 T_base_cam.json을 받아 실습 1부터 다시 합니다.")


if __name__ == "__main__":
    main()
