"""D7 — 움직이기 전에 화면 속 HCR-3A(D3 robot_view.py)로 경로를 구간마다 보여 준다. 로봇에 명령을 보내지 않는다.

쓰는 곳: 2_move_path.py가 실제 장비(real)에서는 Enter를 받기 전에, 연습에서는 sim을 붙였을 때 부른다. 빈칸이 없다.
- 구간 8개: 홈 포즈 → 1 → 2 → 3 → 4 → 5 → 6(직선) → 작업 범위 Z 위쪽 끝까지 곧게 → 홈 포즈(관절 이동). robot_io.move_to, move_home과 같은 순서다
- 창에서 Space나 →를 누르면 다음 구간, ←는 앞 구간이다. 창을 닫으면(Q) 2_move_path.py가 이어 간다
- 주황 점은 손가락 끝이 가는 길, 회색 공 두 개는 물체 윗면과 놓을 곳 윗면이다. 작업대와 다른 물건은 그리지 않는다
- 그릴 수 없으면(D3 폴더나 open3d가 없음, 모델이 이 로봇과 맞지 않음) 이유를 한 줄 출력하고 False를 돌려준다
- 화면 속 로봇은 비공식 모델이다. 이동 전 검사와 비상정지 옆 사람을 대신하지 않는다
필요: ../D3/robot_view.py, ../D3/robot_model/hcr3a.npz, open3d
"""

import importlib.util
from pathlib import Path

import numpy as np

D3_DIR = Path("../D3")
SIM_WINDOW = True  # 시뮬레이션 창이 멈추거나 「응답 없음」이 되는 노트북은 False로 바꾼다. 창만 안 뜨고 나머지는 그대로다


def load_view():
    """D3 robot_view 모듈. 쓸 수 없으면 이유를 출력하고 None을 돌려준다."""
    if not ((D3_DIR / "robot_view.py").exists() and (D3_DIR / "robot_model" / "hcr3a.npz").exists()):
        print("시뮬레이션: ../D3/robot_view.py나 ../D3/robot_model/hcr3a.npz가 없어 창을 띄우지 않습니다. git pull로 code 폴더를 다시 받으세요.")
        return None
    if importlib.util.find_spec("open3d") is None:
        print("시뮬레이션: open3d가 없어 창을 띄우지 않습니다(설치: python -m pip install open3d).")
        return None
    spec = importlib.util.spec_from_file_location("robot_view", D3_DIR / "robot_view.py")  # D3 폴더를 sys.path에 넣지 않는다(같은 이름 파일이 섞이지 않게)
    view = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(view)
    view.SHOW = SIM_WINDOW
    return view


def segments(view, robot_io, robot, real: bool, limits, path: list[tuple]):
    """(구간 이름들, 구간마다의 관절값 목록, 플랜지에서 본 손가락 끝). 화면 속 로봇으로 그릴 수 없으면 None.

    곧게 가지 못하는 구간이 있으면 그 구간까지만 돌려주고 경고를 출력한다."""
    poses = [pose for _, pose, _ in path]
    up = robot_io.Pose(poses[-1].x_mm, poses[-1].y_mm, limits.workspace_mm[2][1], poses[-1].rotation_deg)  # move_home이 먼저 곧게 올리는 자리
    names = [f"홈 포즈 → 1 {path[0][0]}"] + [f"{n} → {n + 1} {path[n][0]}" for n in range(1, len(path))] + [f"{len(path)} → 작업 범위 Z 위쪽 끝까지 곧게"]
    found = view.Preview(real).plan_paths(robot, [robot_io.to_flange(limits, pose) for pose in [*poses, up]])  # 로봇에는 플랜지 자세를 보낸다(move_to와 같다)
    if found is None:
        return None
    paths, tool, done = found
    if done:
        paths.append(view.joint_path(paths[-1][-1], paths[0][0]))
        names.append("관절 이동으로 홈 포즈")
    else:
        tail = " 실제 로봇도 멈출 수 있으니 강사에게 알리세요." if real else ""
        print(f"시뮬레이션: 화면 속 로봇이 「{names[len(paths) - 1]}」 구간을 끝까지 곧게 가지 못합니다(팔이 닿지 않거나 관절이 갑자기 크게 도는 자리). 갈 수 있는 데까지만 보여 줍니다.{tail}")
    tip = np.eye(4)
    tip[2, 3] = limits.tool_offset_mm  # 손가락 끝은 플랜지에서 도구 Z축으로 그리퍼 길이만큼 나와 있다(robot_io.to_tip과 같다)
    return names[: len(paths)], paths, tool @ tip


def show(robot_io, robot, real: bool, limits, path: list[tuple], tops) -> bool:
    """창을 띄워 경로를 구간마다 보여 준다. tops는 회색 공으로 그릴 점들(물체 윗면, 놓을 곳 윗면). 창을 보여 줬으면 True."""
    view = load_view()
    if view is None:
        return False
    print("시뮬레이션: 화면 속 로봇으로 경로를 계산합니다. 몇 초 걸립니다.")
    found = segments(view, robot_io, robot, real, limits, path)
    if found is None:
        return False
    names, paths, tip = found
    scene = view.Scene(tip)
    scene.add_axes()
    scene.add_dots([np.array(top, dtype=float) for top in tops], view.GRAY, 8.0)
    for joints in paths:
        scene.add_path(joints)
    return view.play_steps(scene, paths, names, "움직이기 전 시뮬레이션: Space = 다음 구간, 창을 닫으면 이어 간다")
