"""D8 t01 — 움직이기 전에 DO를 한 번 끈다. 지난 실행이 DO를 켠 채 멈췄을 수 있다.

실행: python t01_release_first.py
"""

class Gripper:
    def __init__(self) -> None:
        self.on = True  # 지난 실행이 DO를 켠 채 멈췄다

    def release(self) -> None:
        self.on = False


gripper = Gripper()
print("프로그램을 시작할 때 DO:", "켬" if gripper.on else "끔")
# TODO(빈칸): 움직이기 전에 DO를 끄는 한 줄. gripper의 메서드를 부른다.
gripper.release()
print("첫 이동 직전 DO:", "켬" if gripper.on else "끔")
