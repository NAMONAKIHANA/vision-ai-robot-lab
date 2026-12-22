import json
import socket
import threading
import time

import numpy as np
import pytest

import dice_pick
import robot_io


class FakeController:
    def __init__(self, pose):
        self.pose = list(pose)
        self.log = []
        self.outputs = [0] * 8
        self.grip_works = True
        self.stays_open = False
        self.alive = True
        self.drop_on_move = False
        self.server = socket.create_server(("127.0.0.1", 0))
        threading.Thread(target=self.status, daemon=True).start()
        threading.Thread(target=self.bridge, daemon=True).start()

    def inputs(self):
        opened = self.outputs[:3] == [0, 1, 0] or self.stays_open
        closed = self.outputs[:3] == [0, 1, 1] and not self.stays_open
        return [int(opened), int(closed and self.grip_works), int(closed and not self.grip_works)] + [0] * 5

    def status(self):
        while self.alive:
            conn, _ = self.server.accept()
            threading.Thread(target=self.stream, args=(conn,), daemon=True).start()

    def stream(self, conn):
        operation = {**robot_io.SAFE_OPERATION, "operationStatus": "SERVO_ON"}
        while self.alive:
            pose = dict(zip(("x", "y", "z", "rx", "ry", "rz"), self.pose))
            topics = {"status/operation": operation, "motion/flange/position": pose, "monitor/io/digital": {"input": self.inputs(), "output": self.outputs}}
            try:
                for name, data in topics.items():
                    conn.sendall(json.dumps({"type": name, "data": {"data": {"data": data}}}).encode() + b"\x0c")
            except OSError:
                return
            time.sleep(0.03)

    def bridge(self):
        while self.alive:
            try:
                conn = socket.create_connection(("127.0.0.1", robot_io.BRIDGE_PORT), 1)
                break
            except OSError:
                time.sleep(0.05)
        conn.settimeout(None)
        for line in conn.makefile():
            request = json.loads(line)
            reply = {"type": "completed", "reply_to": request["id"]}
            if request["type"] == "get_state":
                reply = {"type": "state", "reply_to": request["id"], "pose": self.pose}
            elif request["type"] == "move_linear" and self.drop_on_move:
                self.drop_on_move = False
                conn.shutdown(socket.SHUT_RDWR)
                conn.close()
                threading.Thread(target=self.bridge, daemon=True).start()
                return
            elif request["type"] == "move_linear":
                conn.sendall((json.dumps({"type": "progress", "text": "테스트"}) + "\n").encode())
                self.pose = list(request["pose"].values())
                self.log.append(("move", round(self.pose[2], 1), request["speed"]))
            elif request["type"] == "set_do":
                self.outputs[request["pin"]] = request["value"]
                self.log.append(("do", request["pin"], request["value"]))
            conn.sendall((json.dumps(reply) + "\n").encode())


PLAN = {"x_mm": 313.0, "y_mm": -319.0, "table_z_mm": 0.0, "height_mm": 44.0, "width_mm": [51.0, 54.0], "rz_deg": -65.0, "photo_pose": [127.0, -375.0, 388.0, -172.8, -0.4, -65.0]}


@pytest.fixture
def rig(tmp_path, monkeypatch):
    made = []

    def start(stage, pose):
        with socket.create_server(("127.0.0.1", 0)) as free:
            monkeypatch.setattr(robot_io, "BRIDGE_PORT", free.getsockname()[1])
        fake = FakeController(pose)
        made.append(fake)
        monkeypatch.setattr(dice_pick, "ROBOT_IP", "127.0.0.1")
        monkeypatch.setattr(dice_pick, "GRIP_SETTLE_S", 0.2)
        monkeypatch.setattr(dice_pick, "GRIP_WAIT_S", 0.5)
        monkeypatch.setattr(dice_pick, "PLAN_PATH", tmp_path / "plan.json")
        monkeypatch.setattr(robot_io, "STATUS_PORT", fake.server.getsockname()[1])
        (tmp_path / "plan.json").write_text(json.dumps({**PLAN, "stage": stage}))
        return fake

    yield start
    for fake in made:
        fake.alive = False


def run(*commands):
    robot = robot_io.RealRobot("127.0.0.1", bridge=True)
    try:
        robot.wait_ready()
        for command in commands:
            dice_pick.run_motion(robot, command)
    finally:
        robot.close()


def at(height):
    return [313.0, -319.0, height + dice_pick.TOOL_LENGTH_MM, 180.0, 0.0, -65.0]


def test_hover_goes_100_above_die(rig):
    fake = rig("look", PLAN["photo_pose"])
    run("hover")
    assert fake.log == [("move", 316.0, 20.0)]


def test_grip_closes_with_do1_and_do2_then_lifts(rig):
    fake = rig("near", at(44))
    run("grip")
    assert [e for e in fake.log if e[0] == "move"] == [("move", 195.0, 20.0), ("move", 295.0, 20.0)]
    assert fake.log.index(("do", 0, 0)) < fake.log.index(("do", 2, 1))
    assert fake.outputs == [0, 1, 1, 0, 0, 0, 0, 0]


def test_down_turns_outputs_off_first_and_up_only_lifts(rig):
    fake = rig("lift", at(123))
    fake.outputs[2] = 1
    run("down", "up")
    assert fake.log == [("do", pin, 0) for pin in dice_pick.GRIPPER_DOS] + [("move", 195.0, 20.0), ("move", 295.0, 20.0)]


def test_back_returns_to_photo_pose_and_requires_new_look(rig):
    fake = rig("lift", at(123))
    run("back")
    assert fake.pose == pytest.approx(PLAN["photo_pose"], abs=1e-6)
    with pytest.raises(robot_io.SafetyError):
        dice_pick.load_plan(("look",))


def test_up_is_refused_before_down(rig):
    fake = rig("lift", at(123))
    with pytest.raises(robot_io.SafetyError):
        run("up")
    assert fake.log == []


def test_moved_robot_is_refused(rig):
    fake = rig("hover", at(120))
    with pytest.raises(robot_io.SafetyError):
        run("near")
    assert fake.log == []


def test_stage_order_is_enforced(rig):
    rig("look", PLAN["photo_pose"])
    with pytest.raises(robot_io.SafetyError):
        run("grip")


def test_release_refused_while_standby_is_narrow(rig):
    rig("lift", at(120))
    with pytest.raises(robot_io.SafetyError):
        run("release")


def test_low_target_is_refused():
    with pytest.raises(robot_io.SafetyError):
        robot_io.check_pose(dice_pick.LIMITS, dice_pick.tip_pose(PLAN, 10), 20)


def feed(fake, *commands):
    for command in commands:
        time.sleep(1.5)
        yield command


def test_session_runs_stages_on_one_connection(rig, capsys):
    fake = rig("look", PLAN["photo_pose"])
    dice_pick.session(feed(fake, "hover", "release", "near", "grip"))
    assert [e[1] for e in fake.log if e[0] == "move"] == [316.0, 216.0, 195.0, 295.0]
    out = capsys.readouterr().out
    assert "로봇: 테스트" in out and "멈춤" in out


def test_gripper_that_stays_open_does_not_lift(rig):
    fake = rig("near", at(44))
    fake.stays_open = True
    with pytest.raises(robot_io.SafetyError):
        run("grip")
    assert [e[1] for e in fake.log if e[0] == "move"] == [195.0]
    assert json.loads(dice_pick.PLAN_PATH.read_text(encoding="utf-8"))["stage"] == "down"


def test_closed_with_error_signal_still_lifts(rig):
    fake = rig("near", at(44))
    fake.grip_works = False
    run("grip")
    assert [e[1] for e in fake.log if e[0] == "move"] == [195.0, 295.0]


def fake_look():
    plan = json.loads(dice_pick.PLAN_PATH.read_text(encoding="utf-8"))
    dice_pick.PLAN_PATH.write_text(json.dumps({**plan, "stage": "look"}))


def test_cycle_picks_releases_and_returns(rig, monkeypatch):
    fake = rig("back", PLAN["photo_pose"])
    monkeypatch.setattr(dice_pick, "look", fake_look)
    robot = robot_io.RealRobot("127.0.0.1", bridge=True)
    try:
        robot.wait_ready()
        dice_pick.run_cycle(robot)
    finally:
        robot.close()
    assert [e[1] for e in fake.log if e[0] == "move"] == [316.0, 216.0, 195.0, 295.0, 195.0, 316.0, 388.0]
    assert fake.outputs == [0, 1, 0, 0, 0, 0, 0, 0]


def test_cycle_stops_before_lift_when_gripper_stays_open(rig, monkeypatch):
    fake = rig("back", PLAN["photo_pose"])
    fake.stays_open = True
    monkeypatch.setattr(dice_pick, "look", fake_look)
    robot = robot_io.RealRobot("127.0.0.1", bridge=True)
    try:
        robot.wait_ready()
        with pytest.raises(robot_io.SafetyError):
            dice_pick.run_cycle(robot)
    finally:
        robot.close()
    assert [e[1] for e in fake.log if e[0] == "move"] == [316.0, 216.0, 195.0]


def test_session_opens_and_closes_from_python(rig, capsys):
    fake = rig("down", at(28))
    dice_pick.session(feed(fake, "open", "close"))
    assert [e for e in fake.log if e[2] == 1] == [("do", 1, 1), ("do", 2, 1), ("do", 1, 1)]
    out = capsys.readouterr().out
    assert "완료: open" in out and "완료: close" in out


def test_open_turns_all_signals_off_before_opening(rig):
    fake = rig("down", at(23))
    dice_pick.session(feed(fake, "close", "open"))
    assert fake.log[-6:] == [("do", pin, 0) for pin in dice_pick.GRIPPER_DOS] + [("do", 1, 1)]


def test_open_is_refused_while_holding_the_die(rig):
    fake = rig("lift", at(123))
    dice_pick.session(feed(fake, "open"))
    assert fake.log == []


def test_session_relistens_and_does_not_resume_after_drop(rig, capsys):
    fake = rig("look", PLAN["photo_pose"])
    fake.drop_on_move = True
    dice_pick.session(feed(fake, "hover", "hover", "near"))
    out = capsys.readouterr().out
    assert out.count("연결됨.") == 2
    assert fake.log == []


def scene(height, x_mm, y_mm):
    v, u = np.mgrid[0:1024, 0:1280]
    camera_z = 500.0
    top = camera_z - height
    inside = ((u - 640) * top / 1200 / (x_mm / 2)) ** 2 + ((v - 512) * top / 1200 / (y_mm / 2)) ** 2 < 1
    t_base_cam = np.array([[1, 0, 0, 300], [0, -1, 0, -300], [0, 0, -1, camera_z], [0, 0, 0, 1]], dtype=float)
    return np.where(inside, top, camera_z), (1200.0, 1200.0, 640.0, 512.0), t_base_cam


def test_upright_cylinder_is_found_and_grip_follows_its_height():
    found = dice_pick.find_object(*scene(60.0, 50.0, 50.0))
    assert (found["x_mm"], found["y_mm"]) == pytest.approx((300.0, -300.0), abs=1)
    assert found["height_mm"] == pytest.approx(60.0, abs=1)
    assert dice_pick.stage_heights(found)["down"] == pytest.approx(43.0, abs=1)
    assert dice_pick.stage_heights(found)["near"] == pytest.approx(60.0, abs=1)


def test_long_object_is_refused():
    with pytest.raises(robot_io.SafetyError):
        dice_pick.find_object(*scene(50.0, 64.0, 45.0))


def test_wrong_table_height_is_refused():
    depth, intrinsics, t_base_cam = scene(50.0, 50.0, 50.0)
    t_base_cam[2, 3] += 15
    with pytest.raises(robot_io.SafetyError, match="작업대 높이"):
        dice_pick.find_object(depth, intrinsics, t_base_cam)
