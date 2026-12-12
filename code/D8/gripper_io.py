"""D8 — 그리퍼 자리 DO 신호. 실습실 셀에는 그리퍼가 없어 로봇 컨트롤러의 DO 하나를 켜고 끄는 것으로 대신한다.

  grip()     DO 켬   (그리퍼가 있으면 닫기 = 물체를 잡는다)
  release()  DO 끔   (그리퍼가 있으면 열기 = 물체를 놓는다)
- FakeGripper: 연습 그리퍼. 화면에 출력만 한다
- RealGripper: 실습실 HCR-3A 컨트롤러 DO. 로봇과 같은 브리지 연결(robot.set_do)로 켜고 끈다. 펜던트 스크립트는 PC에 한 번만 접속하므로 DO용 연결을 따로 열지 않는다
DO_NUMBER가 비어 있으면 실습실에서 실행하지 않는다.
"""

from typing import Protocol

DO_NUMBER: int | None = None  # 그리퍼 자리로 쓸 DO 번호. 강사가 알려 주는 번호를 넣는다 (실습 3 시작 전에 받는다. 연습만 하는 실습 1, 2, 4는 비워 둔다)
GRIP_WAIT_S = 0.5  # DO를 바꾼 뒤 다음 이동까지 기다리는 시간(s). 그리퍼가 있으면 다 닫히고 열리는 시간. 강사가 바꾸라고 하지 않으면 그대로 둔다
FAKE_CLOSE_S = 0.4  # 연습 그리퍼가 DO를 바꾼 뒤 다 닫히거나 열리는 데 걸린다고 가정한 시간(s). 강의용 가정이고 실제 그리퍼의 값이 아니다. GRIP_WAIT_S가 이보다 짧으면 연습 그리퍼가 경고한다


class Gripper(Protocol):
    def grip(self) -> None: ...
    def release(self) -> None: ...
    def disconnect(self) -> None: ...
    def settled(self, wait_s: float) -> bool: ...


class FakeGripper:
    """연습 그리퍼. 아무 신호도 바꾸지 않는다."""

    def grip(self) -> None:
        print("연습 그리퍼: DO 켬 (닫기)")

    def release(self) -> None:
        print("연습 그리퍼: DO 끔 (열기)")

    def disconnect(self) -> None:
        pass

    def settled(self, wait_s: float) -> bool:
        """DO를 바꾼 뒤 wait_s만 기다렸을 때 연습 그리퍼가 다 닫히거나 열렸는가."""
        return wait_s >= FAKE_CLOSE_S


class RealGripper:
    """실습실 HCR-3A 컨트롤러의 DO 하나. 로봇 연결(robot)의 set_do로 바꾼다.

    grip, release는 DO를 바꾼 뒤 바로 돌아온다. 기다리는 시간은 1_pick_place.py가 GRIP_WAIT_S로 정한다.
    disconnect는 DO를 바꾸지 않는다. 1_pick_place.py는 이동 중 멈춘 뒤에도 finally에서 disconnect를 부른다.
    robot은 1_pick_place.py가 gripper보다 오래 열어 둔다(robot.close가 gripper.disconnect 뒤에 온다).
    """

    def __init__(self, robot, do_number: int) -> None:
        self._robot = robot
        self._do_number = do_number

    def grip(self) -> None:
        self._robot.set_do(self._do_number, 1)

    def release(self) -> None:
        self._robot.set_do(self._do_number, 0)

    def disconnect(self) -> None:
        pass

    def settled(self, wait_s: float) -> bool:
        """실습실에는 그리퍼가 없어 확인할 것이 없다. 그리퍼를 달면 사양서의 여닫는 시간과 견주도록 고친다."""
        return True


def connect_gripper(real: bool, limits, robot) -> Gripper:
    """real이 아니면 연습 그리퍼(robot은 쓰지 않는다). 실습실이면 robot과 같은 연결로 DO를 바꾼다. 연습 robot.json이나 빈 DO_NUMBER로는 실습실 DO를 바꾸지 않는다."""
    if not real:
        print("연습 그리퍼로 실행합니다. 실습실 DO 신호는 바뀌지 않습니다.")
        return FakeGripper()
    if limits.practice:
        raise SystemExit("robot.json이 연습 파일입니다. 강사가 장비에서 확인한 robot.json으로 바꾸세요.")
    if DO_NUMBER is None:
        raise SystemExit("gripper_io.py의 DO_NUMBER가 비어 있습니다. 강사에게 DO 번호를 받아 DO_NUMBER에 넣으세요.")
    return RealGripper(robot, DO_NUMBER)
