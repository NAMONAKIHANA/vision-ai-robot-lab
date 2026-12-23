"""D8 실제 장비 준비 — dice_pick에서 원통을 집을 때 쓴 값으로 ../D6의 실제 장비 파일을 만든다.

실행: python 0_real_setup.py
로봇을 촬영 자세(dice_pick의 cycle이 끝난 자세)에 두고 실행한다. 지금 자세가 홈 포즈가 된다.
로봇은 상태만 읽고 움직이지 않는다. 펜던트 스크립트도 필요 없다.
결과: ../D6/robot.json, T_base_cam.json, eye_in_hand.json
옛 파일과 연습 place.json은 ../D6/captures/before_real_날짜_시각 폴더로 옮긴다. 실제 장비 place.json은 그대로 둔다.
offset.json은 만들지 않는다. dice_pick은 보정 없이 집었다.
카메라는 6번 축 앞 링크에 달려 있어 6번 축을 돌려도 따라 돌지 않는다. 6번 축이 손-눈 보정 때(CALIB_JOINT6_DEG)보다 더 돈 만큼 카메라 위치를 되돌린다.
CAMERA_SHIFT_MM은 카메라로 구한 X, Y에 더하는 값이다. 12/22~23에 원통과 주사위를 다섯 번 집었을 때 물체가 밀린 거리의 평균(+5.0, +5.0)을 뺀다.
"""

import json
import math
import sys
from datetime import date, datetime
from pathlib import Path

import numpy as np

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "dice_pick"))
import dice_pick
from dice_pick import robot_io

D6 = CODE / "D6"
PLACE = CODE / "D7" / "place.json"
TRAVEL_Z_MM = 140.0
CALIB_JOINT6_DEG = -77.45
CAMERA_SHIFT_MM = (-5.0, -5.0)
STILL_MM, STILL_DEG = 0.2, 0.1


def read_robot():
    robot = robot_io.RealRobot(dice_pick.ROBOT_IP, bridge=False)
    try:
        robot.wait_ready()
        before, joints, after = dice_pick.flange_now(robot), robot.joints_deg(), dice_pick.flange_now(robot)
    finally:
        robot.close()
    distance, angle = dice_pick.pose_gap(before, after)
    if distance > STILL_MM or angle > STILL_DEG:
        raise SystemExit("로봇이 움직이는 중입니다. 멈춘 뒤 다시 실행하세요.")
    return after, joints


def robot_settings(flange, joints) -> dict:
    limits = dice_pick.LIMITS
    tip = robot_io.to_tip(limits, flange)
    robot_io.check_pose(limits, tip, limits.speed_max_mm_s)
    if tip.z_mm < TRAVEL_Z_MM:
        raise SystemExit(f"지금 손가락 끝 Z {tip.z_mm:.1f} mm가 이동 높이 {TRAVEL_Z_MM:.0f} mm보다 낮습니다. 로봇을 촬영 자세로 옮긴 뒤 다시 실행하세요.")
    x, y, z = limits.workspace_mm
    return {
        "practice": False,
        "ip": limits.ip,
        "z_min_mm": limits.z_min_mm,
        "workspace_mm": {"x": list(x), "y": list(y), "z": [z[0], math.ceil(tip.z_mm)]},
        "speed_max_mm_s": limits.speed_max_mm_s,
        "timeout_s": limits.timeout_s,
        "tool_rotation_deg": [180.0, 0.0, round(flange.rotation_deg[2], 3)],
        "home_joints_deg": [round(a, 3) for a in joints],
        "home_tool_pose": [round(a, 3) for a in (flange.x_mm, flange.y_mm, flange.z_mm, *flange.rotation_deg)],
        "travel_z_mm": TRAVEL_Z_MM,
        "tool_offset_mm": limits.tool_offset_mm,
    }


def camera_settings(flange, joints) -> tuple[dict, dict]:
    hand_eye = np.array(json.loads(dice_pick.HAND_EYE.read_text(encoding="utf-8"))["T_tcp_cam"], dtype=float)
    t_flange_tcp = np.eye(4)
    t_flange_tcp[2, 3] = dice_pick.CALIB_TCP_Z_MM
    back = np.eye(4)
    back[:3, :3] = dice_pick.rotation((0.0, 0.0, CALIB_JOINT6_DEG - joints[5]))
    t_flange_cam = back @ t_flange_tcp @ hand_eye
    t_base_flange = np.eye(4)
    t_base_flange[:3, :3] = dice_pick.rotation(flange.rotation_deg)
    t_base_flange[:3, 3] = (flange.x_mm, flange.y_mm, flange.z_mm)
    t_base_cam = t_base_flange @ t_flange_cam
    t_base_cam[:2, 3] += CAMERA_SHIFT_MM
    today = date.today().isoformat()
    return (
        {"practice": False, "setup": "eye_in_hand", "date": today, "T_base_cam": t_base_cam.tolist()},
        {"date": today, "T_flange_cam": t_flange_cam.tolist()},
    )


def move_old_files() -> None:
    paths = [D6 / name for name in ("robot.json", "T_base_cam.json", "eye_in_hand.json", "offset.json", "base_target.json")]
    if PLACE.exists() and json.loads(PLACE.read_text(encoding="utf-8")).get("practice") is not False:
        paths.append(PLACE)
    old = [path for path in paths if path.exists()]
    if not old:
        return
    folder = D6 / "captures" / f"before_real_{datetime.now():%m%d_%H%M%S}"
    folder.mkdir(parents=True)
    for path in old:
        path.rename(folder / path.name)
    print(f"옛 파일을 옮김: {folder}  ({', '.join(path.name for path in old)})")


def main() -> None:
    try:
        flange, joints = read_robot()
        robot = robot_settings(flange, joints)
        camera, hand = camera_settings(flange, joints)
    except (robot_io.SafetyError, OSError) as error:
        raise SystemExit(f"멈춤: {error} 아무 파일도 바꾸지 않았습니다.") from None
    move_old_files()
    for name, data in (("robot.json", robot), ("T_base_cam.json", camera), ("eye_in_hand.json", hand)):
        (D6 / name).write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")
        print(f"저장: D6/{name}")
    print(f"홈 포즈(플랜지): {robot['home_tool_pose']}")
    if not PLACE.exists():
        print("다음: 원통을 놓을 곳에 두고 python find_cylinder.py, 이어서 code/D7에서 python 1_save_place.py를 실행하세요.")


if __name__ == "__main__":
    main()
