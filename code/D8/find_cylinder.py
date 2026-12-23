"""D8 실제 장비 1~3단계 — model.pt 없이 dice_pick 방식(높이)으로 원통이나 주사위 하나를 찾아 D5, D6 결과 파일을 만든다.

실행: python find_cylinder.py          촬영, 검출, 좌표변환을 차례로 한다 (놓을 곳을 저장하기 전에 쓴다)
      python find_cylinder.py capture | detect | base   한 단계만 (2_run_all.py real과 D9 앱이 부른다)
필요: 0_real_setup.py가 만든 ../D6/robot.json, ../D6/T_base_cam.json. 로봇은 홈 포즈에 있어야 한다
로봇은 상태만 읽고 움직이지 않는다. 펜던트 스크립트도 필요 없다.
클래스는 CLASSES의 높이와 폭 범위로 정한다. 어느 범위에도 들지 않으면 멈춘다. 화면 안에는 물체가 하나만 있어야 한다.
"""

import csv
import json
import sys
from pathlib import Path

import cv2
import numpy as np

CODE = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(CODE / "dice_pick"))
import dice_pick
from dice_pick import robot_io

CLASSES = {
    "원통": {"height_mm": (35.0, 45.0), "width_mm": (34.0, 45.0)},
    "주사위": {"height_mm": (39.0, 49.0), "width_mm": (47.0, 60.0)},
}
D5, D6 = CODE / "D5", CODE / "D6"
CAP = D5 / "captures"
COLOR, DEPTH, MASK, VIEW = (CAP / name for name in ("scene_color.png", "scene_depth.tiff", "target_mask.png", "target.png"))
TARGET, OBJECTS = D5 / "target.json", D5 / "objects.csv"
INTRINSICS, EXTRINSIC, BASE = D6 / "intrinsics.json", D6 / "T_base_cam.json", D6 / "base_target.json"
EDGE_PX = 11
HOME_GAP_MM = 1.0
HOME_GAP_DEG = 0.5


def write_image(path: Path, image: np.ndarray) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    cv2.imencode(path.suffix, image)[1].tofile(str(path))


def read_image(path: Path) -> np.ndarray:
    if not path.exists():
        raise SystemExit(f"{path.name}이 없습니다. python find_cylinder.py capture를 먼저 실행하세요.")
    return cv2.imdecode(np.fromfile(str(path), np.uint8), cv2.IMREAD_UNCHANGED)


def read_real_json(path: Path) -> dict:
    if not path.exists():
        raise SystemExit(f"{path.name}이 없습니다. code/D8에서 python 0_real_setup.py를 먼저 실행하세요.")
    data = json.loads(path.read_text(encoding="utf-8"))
    if data.get("practice") is not False:
        raise SystemExit(f"{path.name}이 연습 파일입니다. code/D8에서 python 0_real_setup.py를 먼저 실행하세요.")
    return data


def write_json(path: Path, data: dict) -> None:
    path.write_text(json.dumps(data, ensure_ascii=False, indent=2), encoding="utf-8")


def require_photo_pose(robot, limits) -> None:
    distance, angle = dice_pick.pose_gap(dice_pick.flange_now(robot), limits.home_pose)
    if distance > HOME_GAP_MM or angle > HOME_GAP_DEG or not robot_io.at_home(robot, limits):
        raise SystemExit(f"로봇이 홈 포즈에서 {distance:.1f} mm, {angle:.1f}° 벗어나 있습니다. 홈 포즈로 옮긴 뒤 다시 촬영하세요.")


def capture() -> None:
    read_real_json(D6 / "robot.json")
    limits = robot_io.load_limits(D6 / "robot.json")
    if limits.home_pose is None:
        raise SystemExit("robot.json에 홈 포즈가 없습니다. code/D8에서 python 0_real_setup.py를 먼저 실행하세요.")
    for path in (COLOR, DEPTH, TARGET, MASK, BASE):
        path.unlink(missing_ok=True)
    robot = robot_io.RealRobot(limits.ip, bridge=False)
    try:
        robot.wait_ready()
        require_photo_pose(robot, limits)
        color, depth, (fx, fy, cx, cy) = dice_pick.capture()
        require_photo_pose(robot, limits)
    finally:
        robot.close()
    write_json(INTRINSICS, {"practice": False, "fx": fx, "fy": fy, "cx": cx, "cy": cy})
    write_image(DEPTH, depth)
    write_image(COLOR, color)
    write_image(VIEW, color)
    print("저장: D5/captures/scene_color.png, scene_depth.tiff")


def classify(found: dict) -> str:
    height, (low, high) = found["height_mm"], found["width_mm"]
    for name, size in CLASSES.items():
        (h_min, h_max), (w_min, w_max) = size["height_mm"], size["width_mm"]
        if h_min <= height <= h_max and w_min <= low and high <= w_max:
            return name
    raise SystemExit(f"물체 크기(높이 {height:.1f} mm, 폭 {low:.1f}~{high:.1f} mm)가 {', '.join(CLASSES)} 어느 쪽과도 맞지 않습니다. find_cylinder.py의 CLASSES를 확인하세요.")


def rejected(depth: np.ndarray, k: tuple, t: np.ndarray) -> list[tuple[tuple[int, int, int, int], str]]:
    points, valid = dice_pick.base_points(depth, k, t)
    a, b, c = dice_pick.fit_table(points, valid)
    height = np.nan_to_num(points[..., 2] - (a * points[..., 0] + b * points[..., 1] + c), nan=0.0)
    low, high = dice_pick.OBJECT_HEIGHT_MM
    mask = cv2.morphologyEx((valid & (height > 8) & (height < high + 10)).astype(np.uint8), cv2.MORPH_OPEN, np.ones((5, 5), np.uint8))
    count, labels, stats, _ = cv2.connectedComponentsWithStats(mask)
    rows, cols = depth.shape[:2]
    out = []
    for n in range(1, count):
        x, y, w, h, area = (int(v) for v in stats[n])
        if area < 1000 or np.percentile(height[labels == n], 99) < low:
            continue
        side = ("왼쪽", "가운데", "오른쪽")[min(2, 3 * (x + w // 2) // cols)]
        cut = x <= 2 or y <= 2 or x + w >= cols - 2 or y + h >= rows - 2
        why = "화면 끝에 잘렸습니다" if cut else "일부가 그리퍼에 가렸거나 크기가 다릅니다"
        out.append(((x, y, w, h), f"사진 {side} 물체는 {why}"))
    return out


def find() -> tuple[str, dict, np.ndarray, np.ndarray]:
    k, t = read_real_json(INTRINSICS), np.array(read_real_json(EXTRINSIC)["T_base_cam"], dtype=float)
    depth = read_image(DEPTH)
    try:
        found, blob = dice_pick.find_object_mask(depth, (k["fx"], k["fy"], k["cx"], k["cy"]), t)
    except robot_io.SafetyError as error:
        if "후보가 0개" in str(error):
            seen = rejected(depth, (k["fx"], k["fy"], k["cx"], k["cy"]), t)
            if seen:
                view = read_image(COLOR)
                for (x, y, w, h), _ in seen:
                    cv2.rectangle(view, (x, y), (x + w, y + h), (0, 0, 255), 4)
                write_image(VIEW, view)
                raise SystemExit(f"물체 전체가 보이지 않습니다. {', '.join(why for _, why in seen)}. 물체 하나만 화면 안쪽으로 옮기고 다시 촬영하세요.") from None
            raise SystemExit(f"목표 물체({', '.join(CLASSES)})가 없습니다. 물체 하나를 카메라 화면 안에 두세요.") from None
        raise SystemExit(str(error)) from None
    whole = cv2.dilate(blob.astype(np.uint8), np.ones((EDGE_PX, EDGE_PX), np.uint8)) > 0
    return classify(found), found, whole & np.isfinite(depth) & (depth > 0), depth


def detect() -> None:
    for path in (TARGET, MASK):
        path.unlink(missing_ok=True)
    name, found, mask, depth = find()
    contours, _ = cv2.findContours(mask.astype(np.uint8), cv2.RETR_EXTERNAL, cv2.CHAIN_APPROX_SIMPLE)
    u, v = round(found["u"], 1), round(found["v"], 1)
    z, z_top = (round(float(a), 1) for a in (np.median(depth[mask]), np.percentile(depth[mask], 5)))
    write_image(MASK, mask.astype(np.uint8) * 255)
    color = read_image(COLOR)
    cv2.drawContours(color, contours, -1, (0, 120, 255), 4)
    cv2.drawMarker(color, (round(u), round(v)), (0, 0, 255), cv2.MARKER_CROSS, 60, 3)
    write_image(VIEW, color)
    with OBJECTS.open("w", newline="", encoding="utf-8") as f:
        w = csv.writer(f)
        w.writerow(["no", "class", "score", "u", "v", "z_mm", "z_top_mm", "angle_deg", "area_px", "nan_pct"])
        w.writerow([0, name, 1.0, u, v, z, z_top, 0.0, int(mask.sum()), 0.0])
    write_json(
        TARGET,
        {
            "class": name, "name": name, "score": 1.0, "u": u, "v": v, "z_mm": z, "z_top_mm": z_top, "angle_deg": 0.0,
            "color": COLOR.relative_to(D5).as_posix(), "depth": DEPTH.relative_to(D5).as_posix(), "mask": MASK.relative_to(D5).as_posix(),
        },
    )
    low, high = found["width_mm"]
    print(f"{name}: u {u}  v {v}  높이 {found['height_mm']:.1f} mm  폭 {low:.1f}~{high:.1f} mm")


def base() -> None:
    BASE.unlink(missing_ok=True)
    name, found, mask, _ = find()
    low, high = found["width_mm"]
    result = {
        "name": name,
        "x_mm": round(found["x_mm"], 1),
        "y_mm": round(found["y_mm"], 1),
        "z_mm": round(found["table_z_mm"] + found["height_mm"], 1),
        "table_z_mm": round(found["table_z_mm"], 1),
        "height_mm": round(found["height_mm"], 1),
        "yaw_base_deg": None,
        "spread_ratio": round(high / low, 2),
        "points": int(mask.sum()),
        "image_angle_deg": 0.0,
        "practice": False,
    }
    write_json(BASE, result)
    print(f"베이스 좌표: X {result['x_mm']}  Y {result['y_mm']}  윗면 Z {result['z_mm']}  작업대 Z {result['table_z_mm']}  높이 {result['height_mm']} mm")


def main() -> None:
    steps = {"capture": capture, "detect": detect, "base": base}
    names = sys.argv[1:] or list(steps)
    if len(sys.argv) > 2 or names[0] not in steps:
        raise SystemExit("인자는 없거나 capture, detect, base 중 하나입니다.")
    try:
        for name in names:
            steps[name]()
    except (robot_io.SafetyError, OSError) as error:
        raise SystemExit(f"멈춤: {error}") from None


if __name__ == "__main__":
    main()
