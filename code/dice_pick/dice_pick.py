import argparse
import json
import math
import queue
import sys
import threading
import time
from pathlib import Path

import cv2
import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / "D6"))
import robot_io
from robot_io import Limits, Pose, RealRobot, SafetyError

ROBOT_IP = "192.168.3.10"
HAND_EYE = Path.home() / "Desktop/opencv/project1/261218/dataset/result/T_tcp_cam.json"
CALIB_TCP_Z_MM = 112.0
TOOL_LENGTH_MM = 172.0
OPEN_DOS, CLOSE_DOS = (1,), (2, 1)
OPENED_DI, GRIPPED_DI, ERROR_DI = 0, 1, 2
GRIPPER_DOS = (0, 1, 2, 3, 4)
STANDBY1_MM = 75.0
GRIP_SETTLE_S = 1.0
GRIP_WAIT_S = 5.0
BRIDGE_WAIT_S = 3600.0
KEEPALIVE_S = 1.0
SPEED_MM_S = 20.0
HOVER_ABOVE_MM = 100.0
GRIP_TIP_MM = 23.0
LIFT_MM = 100.0
TABLE_RANGE_MM = (-10.0, 10.0)
OBJECT_HEIGHT_MM = (25.0, 100.0)
OBJECT_WIDTH_MM = (34.0, 65.0)
ROUND_GAP_MM = 6.0
GRIP_BELOW_TOP_MM = 17.0
GRIP_TIP_MIN_MM = 16.0
SAME_POSE_MM = 2.0
SAME_POSE_DEG = 1.0
PLAN_PATH = HERE / "plan.json"
IMAGE_PATH = HERE / "plan.png"

LIMITS = Limits(
    practice=False,
    ip=ROBOT_IP,
    z_min_mm=15.0,
    workspace_mm=((0.0, 450.0), (-480.0, -100.0), (15.0, 330.0)),
    speed_max_mm_s=SPEED_MM_S,
    timeout_s=60.0,
    tool_rotation_deg=(180.0, 0.0, 0.0),
    tool_offset_mm=TOOL_LENGTH_MM,
)


def rotation(rotation_deg):
    rx, ry, rz = (math.radians(a) for a in rotation_deg)
    cx, sx, cy, sy, cz, sz = math.cos(rx), math.sin(rx), math.cos(ry), math.sin(ry), math.cos(rz), math.sin(rz)
    r_x = np.array([[1, 0, 0], [0, cx, -sx], [0, sx, cx]])
    r_y = np.array([[cy, 0, sy], [0, 1, 0], [-sy, 0, cy]])
    r_z = np.array([[cz, -sz, 0], [sz, cz, 0], [0, 0, 1]])
    return r_z @ r_y @ r_x


def base_from_camera(flange, hand_eye):
    t_base_flange = np.eye(4)
    t_base_flange[:3, :3] = rotation(flange.rotation_deg)
    t_base_flange[:3, 3] = (flange.x_mm, flange.y_mm, flange.z_mm)
    t_flange_tcp = np.eye(4)
    t_flange_tcp[2, 3] = CALIB_TCP_Z_MM
    return t_base_flange @ t_flange_tcp @ hand_eye


def base_points(depth, intrinsics, t_base_cam):
    fx, fy, cx, cy = intrinsics
    v, u = np.mgrid[0 : depth.shape[0], 0 : depth.shape[1]]
    valid = np.isfinite(depth) & (depth > 0)
    z = np.where(valid, depth, np.nan).astype(float)
    camera = np.dstack([(u - cx) * z / fx, (v - cy) * z / fy, z])
    return camera @ t_base_cam[:3, :3].T + t_base_cam[:3, 3], valid


def fit_table(points, valid):
    near = valid & (np.abs(np.nan_to_num(points[..., 2], nan=1e9)) < 25)
    sample = points[near][::7]
    if len(sample) < 2000:
        raise SafetyError("작업대 면을 찾지 못했습니다.")
    keep = sample
    for _ in range(8):
        a = np.c_[keep[:, :2], np.ones(len(keep))]
        coef = np.linalg.lstsq(a, keep[:, 2], rcond=None)[0]
        residual = sample[:, 2] - np.c_[sample[:, :2], np.ones(len(sample))] @ coef
        keep = sample[np.abs(residual) < max(1.5, 2 * np.median(np.abs(residual)))]
    return coef


def find_object(depth, intrinsics, t_base_cam):
    return find_object_mask(depth, intrinsics, t_base_cam)[0]


def find_object_mask(depth, intrinsics, t_base_cam):
    points, valid = base_points(depth, intrinsics, t_base_cam)
    coef = fit_table(points, valid)
    table = points[..., 0] * coef[0] + points[..., 1] * coef[1] + coef[2]
    height = np.nan_to_num(points[..., 2] - table, nan=0.0)
    mask = (valid & (height > 8) & (height < OBJECT_HEIGHT_MM[1] + 10)).astype(np.uint8)
    mask = cv2.morphologyEx(mask, cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    found, blobs = [], []
    for n in range(1, count):
        if stats[n, cv2.CC_STAT_AREA] < 3000:
            continue
        blob = labels == n
        x, y, w, h = stats[n, :4]
        if x <= 2 or y <= 2 or x + w >= depth.shape[1] - 2 or y + h >= depth.shape[0] - 2:
            continue
        top_height = float(np.percentile(height[blob], 99))
        sides = cv2.minAreaRect(points[blob][:, :2].astype(np.float32))[1]
        if not OBJECT_HEIGHT_MM[0] <= top_height <= OBJECT_HEIGHT_MM[1]:
            continue
        if min(sides) < OBJECT_WIDTH_MM[0] or max(sides) > OBJECT_WIDTH_MM[1] or max(sides) - min(sides) > ROUND_GAP_MM:
            continue
        top = blob & (height > top_height - 2)
        rows, cols = np.nonzero(top)
        x_mm, y_mm = points[top][:, :2].mean(axis=0)
        blobs.append(blob)
        found.append(
            {
                "x_mm": float(x_mm),
                "y_mm": float(y_mm),
                "table_z_mm": float(coef[0] * x_mm + coef[1] * y_mm + coef[2]),
                "height_mm": top_height,
                "width_mm": [float(min(sides)), float(max(sides))],
                "grip_tip_mm": max(GRIP_TIP_MIN_MM, top_height - GRIP_BELOW_TOP_MM),
                "u": float(cols.mean()),
                "v": float(rows.mean()),
            }
        )
    if len(found) != 1:
        raise SafetyError(f"물체 후보가 {len(found)}개입니다. 1개일 때만 진행합니다.")
    target = found[0]
    if not TABLE_RANGE_MM[0] <= target["table_z_mm"] <= TABLE_RANGE_MM[1]:
        raise SafetyError(f"작업대 높이 Z {target['table_z_mm']:.1f} mm가 예상 범위 밖입니다. 보정을 확인하세요.")
    return target, blobs[0]


def capture():
    from mecheye.area_scan_3d_camera import Camera, CameraIntrinsics, Frame2DAnd3D

    cameras = Camera.discover_cameras()
    if len(cameras) != 1:
        raise SafetyError(f"카메라가 {len(cameras)}대 보입니다. 1대일 때만 진행합니다.")
    camera = Camera()
    status = camera.connect(cameras[0])
    if not status.is_ok():
        raise SafetyError(f"카메라 연결 실패: {status.error_description}")
    try:
        frame, values = Frame2DAnd3D(), CameraIntrinsics()
        for status in (camera.capture_2d_and_3d(frame), camera.get_camera_intrinsics(values)):
            if not status.is_ok():
                raise SafetyError(f"촬영 실패: {status.error_description}")
        color = frame.frame_2d().get_color_image().data().copy()
        depth = frame.frame_3d().get_depth_map().data().copy()
        m = values.depth.camera_matrix
        return color, depth, (m.fx, m.fy, m.cx, m.cy)
    finally:
        camera.disconnect()


def flange_now(robot):
    p = robot.status("motion/flange/position")
    return Pose(p["x"], p["y"], p["z"], (p["rx"], p["ry"], p["rz"]))


def pose_gap(a, b):
    distance = math.dist((a.x_mm, a.y_mm, a.z_mm), (b.x_mm, b.y_mm, b.z_mm))
    cosine = (np.trace(rotation(a.rotation_deg).T @ rotation(b.rotation_deg)) - 1) / 2
    return distance, math.degrees(math.acos(max(-1.0, min(1.0, cosine))))


def tip_pose(plan, height_mm):
    return Pose(plan["x_mm"], plan["y_mm"], plan["table_z_mm"] + height_mm, (180.0, 0.0, plan["rz_deg"]))


def stage_heights(plan):
    grip_tip = plan.get("grip_tip_mm", GRIP_TIP_MM)
    return {
        "hover": plan["height_mm"] + HOVER_ABOVE_MM,
        "released": plan["height_mm"] + HOVER_ABOVE_MM,
        "near": plan["height_mm"],
        "grip": grip_tip,
        "lift": grip_tip + LIFT_MM,
        "down": grip_tip,
    }


def look():
    robot = RealRobot(ROBOT_IP, bridge=False)
    try:
        robot.wait_ready()
        before = flange_now(robot)
        color, depth, intrinsics = capture()
        after = flange_now(robot)
    finally:
        robot.close()
    if pose_gap(before, after)[0] > 0.5 or pose_gap(before, after)[1] > 0.2:
        raise SafetyError("촬영 중 로봇이 움직였습니다. 다시 촬영하세요.")
    hand_eye = np.array(json.loads(HAND_EYE.read_text(encoding="utf-8"))["T_tcp_cam"], dtype=float)
    plan = find_object(depth, intrinsics, base_from_camera(after, hand_eye))
    plan["rz_deg"] = after.rotation_deg[2]
    plan["stage"] = "look"
    plan["photo_pose"] = [after.x_mm, after.y_mm, after.z_mm, *after.rotation_deg]
    for height in stage_heights(plan).values():
        robot_io.check_pose(LIMITS, tip_pose(plan, height), SPEED_MM_S)
    PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")
    cv2.drawMarker(color, (round(plan["u"]), round(plan["v"])), (0, 0, 255), cv2.MARKER_CROSS, 60, 3)
    cv2.imencode(".png", color)[1].tofile(str(IMAGE_PATH))
    show(plan)


def show(plan):
    low, high = plan["width_mm"]
    print(f"물체 X {plan['x_mm']:.1f}  Y {plan['y_mm']:.1f} mm, 높이 {plan['height_mm']:.1f}, 폭 {low:.1f}~{high:.1f} mm, 작업대 Z {plan['table_z_mm']:.1f} mm")
    for name, height in stage_heights(plan).items():
        tip = tip_pose(plan, height)
        print(f"  {name:5s} 손가락 끝 Z {tip.z_mm:6.1f}  플랜지 Z {robot_io.to_flange(LIMITS, tip).z_mm:6.1f} mm")


def load_plan(stages):
    if not PLAN_PATH.exists():
        raise SafetyError("plan.json이 없습니다. look을 먼저 실행하세요.")
    plan = json.loads(PLAN_PATH.read_text(encoding="utf-8"))
    if plan["stage"] not in stages:
        raise SafetyError(f"지금 단계는 {plan['stage']}입니다. 이 명령은 {', '.join(stages)} 다음에만 실행합니다.")
    return plan


def save_stage(plan, stage):
    plan["stage"] = stage
    PLAN_PATH.write_text(json.dumps(plan, indent=2), encoding="utf-8")


def require_ready(robot):
    operation = robot.status("status/operation")
    if operation.get("operationStatus") != "SERVO_ON" or not robot.estop_released():
        raise SafetyError(f"로봇이 움직일 상태가 아닙니다: {operation.get('operationStatus')}")


def require_at(robot, expected):
    distance, angle = pose_gap(flange_now(robot), expected)
    if distance > SAME_POSE_MM or angle > SAME_POSE_DEG:
        raise SafetyError(f"로봇이 예상 자세에서 {distance:.1f} mm, {angle:.1f}° 벗어나 있습니다. look부터 다시 하세요.")


def go(robot, plan, height_mm):
    target = tip_pose(plan, height_mm)
    robot_io.move_to(robot, LIMITS, target, SPEED_MM_S)
    time.sleep(0.3)
    require_at(robot, robot_io.to_flange(LIMITS, target))
    print(f"도착: 손가락 끝 X {target.x_mm:.1f}  Y {target.y_mm:.1f}  Z {target.z_mm:.1f} mm")


def switch_gripper(robot, on_pins, done):
    gripper_off(robot)
    for pin in on_pins:
        robot.set_do(pin, 1)
    time.sleep(GRIP_SETTLE_S)
    deadline = time.monotonic() + GRIP_WAIT_S
    while True:
        io = robot.status("monitor/io/digital")
        if done(io["input"]) or time.monotonic() > deadline:
            break
        time.sleep(0.1)
    print(f"DO {io['output']}  DI {io['input']}")
    if not done(io["input"]):
        raise SafetyError("그리퍼가 움직였다는 신호가 오지 않았습니다. 로봇은 움직이지 않습니다.")


def is_opened(inputs):
    return inputs[OPENED_DI] == 1


def is_closed(inputs):
    return inputs[OPENED_DI] == 0 and (inputs[GRIPPED_DI] == 1 or inputs[ERROR_DI] == 1)


def open_gripper(robot):
    load_plan(("back", "look", "hover", "down"))
    require_ready(robot)
    switch_gripper(robot, OPEN_DOS, is_opened)


def close_gripper(robot):
    load_plan(("down",))
    require_ready(robot)
    switch_gripper(robot, CLOSE_DOS, is_closed)


def gripper_off(robot):
    for pin in GRIPPER_DOS:
        robot.set_do(pin, 0)
    time.sleep(0.3)
    output = robot.status("monitor/io/digital")["output"]
    if any(output[pin] for pin in GRIPPER_DOS):
        raise SafetyError(f"그리퍼 출력이 꺼지지 않았습니다: {output}")
    print(f"그리퍼 출력 끔: DO {output}")


def require_wide_open(plan):
    if STANDBY1_MM < max(plan["width_mm"]) + 8:
        raise SafetyError(f"대기위치 1이 {STANDBY1_MM:.0f} mm라 물체를 놓을 수 없습니다. JRT 프로그램에서 넓힌 뒤 STANDBY1_MM을 같은 값으로 고치세요.")


def run_motion(robot, command):
    needed = {"hover": ("look",), "near": ("hover",), "grip": ("near",), "release": ("lift",), "down": ("near", "lift"), "up": ("down",), "back": ("lift", "hover", "released")}
    plan = load_plan(needed[command])
    heights = stage_heights(plan)
    if command == "release":
        require_wide_open(plan)
    x, y, z, *angles = plan["photo_pose"]
    photo = Pose(x, y, z, tuple(angles))
    if command == "hover":
        expected = photo
    else:
        expected = robot_io.to_flange(LIMITS, tip_pose(plan, heights[plan["stage"]]))
    require_ready(robot)
    require_at(robot, expected)
    save_stage(plan, f"{command} 중단")
    if command in ("hover", "near"):
        go(robot, plan, heights[command])
        save_stage(plan, command)
    elif command == "down":
        gripper_off(robot)
        go(robot, plan, heights["down"])
        save_stage(plan, "down")
    elif command == "back":
        robot_io.move_to(robot, LIMITS, robot_io.to_tip(LIMITS, photo), SPEED_MM_S)
        time.sleep(0.3)
        require_at(robot, photo)
        save_stage(plan, "back")
        print("촬영 자세로 돌아왔습니다. look으로 다시 촬영하세요.")
    elif command == "up":
        go(robot, plan, heights["lift"])
        save_stage(plan, "lift")
    elif command == "grip":
        go(robot, plan, heights["grip"])
        save_stage(plan, "down")
        switch_gripper(robot, CLOSE_DOS, is_closed)
        save_stage(plan, "grip 중단")
        go(robot, plan, heights["lift"])
        save_stage(plan, "lift")
    else:
        go(robot, plan, heights["grip"])
        switch_gripper(robot, OPEN_DOS, is_opened)
        go(robot, plan, heights["hover"])
        save_stage(plan, "released")


def run_cycle(robot):
    open_gripper(robot)
    log("  1/6 촬영")
    look()
    for number, command in enumerate(("hover", "near", "grip", "release", "back"), 2):
        log(f"  {number}/6 {command}")
        run_motion(robot, command)


def log(text):
    print(f"[{time.strftime('%H:%M:%S')}] {text}", flush=True)


class LoggingRobot(RealRobot):
    def _bridge_read(self, timeout_s, want):
        def seen(message):
            if message.get("type") == "progress":
                log(f"  로봇: {message.get('text')}")
                return False
            return want(message)

        return super()._bridge_read(timeout_s, seen)


def serve(robot, commands):
    while True:
        try:
            command = commands.get(timeout=KEEPALIVE_S)
        except queue.Empty:
            robot.bridge_state()
            continue
        if command == "quit":
            return
        if command not in ("look", "hover", "near", "grip", "release", "down", "up", "back", "open", "close", "cycle"):
            log(f"모르는 명령: {command}")
            continue
        log(f"시작: {command}")
        try:
            if command == "look":
                look()
            elif command == "cycle":
                run_cycle(robot)
            elif command == "open":
                open_gripper(robot)
            elif command == "close":
                close_gripper(robot)
            else:
                run_motion(robot, command)
            log(f"완료: {command}")
        except SafetyError as error:
            log(f"멈춤: {error}")
            if robot._moving_id is not None:
                raise
        robot.bridge_state()


def session(lines):
    robot_io.BRIDGE_WAIT_S = BRIDGE_WAIT_S
    commands = queue.Queue()

    def read():
        for line in lines:
            commands.put(line.strip())
        commands.put("quit")

    reader = None
    while True:
        robot = LoggingRobot(ROBOT_IP, bridge=True)
        try:
            robot.wait_ready()
            if reader is None:
                reader = threading.Thread(target=read, daemon=True)
                reader.start()
            while not commands.empty():
                log(f"연결 전에 들어온 명령을 버림: {commands.get()}")
            log("연결됨. 명령 대기: look, hover, near, grip, release, down, up, back, open, close, cycle, quit")
            serve(robot, commands)
            return
        except (SafetyError, OSError) as error:
            log(f"연결 끊김: {error}")
        finally:
            robot.close()


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("command", choices=("look", "session"))
    args = parser.parse_args()
    command = args.command
    try:
        look() if command == "look" else session(sys.stdin)
    except (SafetyError, OSError) as error:
        raise SystemExit(f"종료: {error}") from None


if __name__ == "__main__":
    main()
