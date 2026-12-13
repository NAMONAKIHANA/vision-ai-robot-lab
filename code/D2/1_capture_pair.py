"""D2 실습 1 — 카메라의 지금 설정 그대로 빈 작업대(바닥)와 물체를 놓은 장면을 찍어 저장한다.

실행: python 1_capture_pair.py
- 카메라 설정(3D 노출, 표면 평활화)은 바꾸지 않는다. 지금 값을 읽어 captures/camera_setting.json에 기록만 한다.
- captures/floor_depth.tiff가 없으면 빈 작업대를 먼저 찍고, 이어서 물체 장면을 찍는다
- 있으면 물체 장면만 찍는다 (찍어 둔 바닥을 계속 쓴다)
- 실행할 때마다 바닥 depth를 네 구석과 가운데에서 출력하고 captures/floor_points.json에 저장한다.
  다섯 곳의 최대 − 최소와, submit.py의 TAPE_CENTER_MM(줄자로 잰 가운데 거리)과 가운데 depth의 차이도 출력한다.
카메라나 작업대가 움직였으면 captures/floor_depth.tiff를 지우고 다시 실행한다.
결과: captures/camera_setting.json(찍은 설정), captures/floor_depth.tiff, captures/scene_color.png, captures/scene_depth.tiff, captures/floor_points.json
"""

import json
from pathlib import Path

import cv2
import numpy as np

from submit import TAPE_CENTER_MM


SAVE_DIR = Path("captures")
FLOOR = SAVE_DIR / "floor_depth.tiff"
# 바닥 depth를 읽을 다섯 곳. (세로, 가로) 위치를 화면 크기의 비율로 적었다
POINTS = {"왼쪽 위": (0.05, 0.05), "오른쪽 위": (0.05, 0.95), "가운데": (0.5, 0.5),
          "왼쪽 아래": (0.95, 0.05), "오른쪽 아래": (0.95, 0.95)}
# floor_points.json에 쓰는 이름. POINTS와 같은 순서다
POINT_KEYS = ("left_top", "right_top", "center", "left_bottom", "right_bottom")



def read_setting(camera) -> tuple[list[float] | None, str | None]:
    """카메라의 지금 3D 노출 시간 목록(ms)과 표면 평활화 글자(Off, Weak, Normal, Strong)를 읽는다. 못 읽은 것은 None. D1 t19, t20과 같은 방법이다."""
    from mecheye.area_scan_3d_camera import (
        PointCloudSurfaceSmoothing,
        Scanning3DExposureSequence,
    )
    from mecheye.shared import show_error

    user_set = camera.current_user_set()
    error, sequence = user_set.get_float_array_value(Scanning3DExposureSequence.name)
    exposure = list(sequence) if error.is_ok() else None
    if not error.is_ok():
        show_error(error)
    error, value = user_set.get_enum_value(PointCloudSurfaceSmoothing.name)
    smoothing = None
    if error.is_ok():
        smoothing = {PointCloudSurfaceSmoothing.Value_Off: "Off", PointCloudSurfaceSmoothing.Value_Weak: "Weak",
                     PointCloudSurfaceSmoothing.Value_Normal: "Normal", PointCloudSurfaceSmoothing.Value_Strong: "Strong"}.get(value)
    else:
        show_error(error)
    return exposure, smoothing


def capture(camera):
    """컬러와 depth를 한 번 찍는다. 실패하면 None."""
    from mecheye.area_scan_3d_camera import Frame2DAnd3D
    from mecheye.shared import show_error

    frame = Frame2DAnd3D()
    status = camera.capture_2d_and_3d(frame)
    if not status.is_ok():
        show_error(status)
        return None
    color = frame.frame_2d().get_color_image().data()  # H x W x 3, uint8 (BGR)
    depth = frame.frame_3d().get_depth_map().data()  # H x W, float32, 단위 mm
    return color, depth


def print_floor(floor) -> None:
    """다섯 곳의 바닥 depth를 출력하고 floor_points.json에 저장한다. 한 곳은 21 x 21 칸의 중앙값(빈 픽셀 제외).

    21 x 21 칸이 모두 빈 픽셀이면 그곳 값은 null로 저장한다.
    """
    h, w = floor.shape
    saved = {}
    print("바닥 depth (mm, 작을수록 카메라에 가깝다)")
    for key, (name, (fv, fu)) in zip(POINT_KEYS, POINTS.items()):
        v, u = int(fv * (h - 1)), int(fu * (w - 1))
        patch = floor[max(v - 10, 0):v + 11, max(u - 10, 0):u + 11]
        good = patch[np.isfinite(patch) & (patch > 0)]
        value = float(np.median(good)) if good.size else None
        saved[f"{key}_mm"] = value
        print(f"  {name}: {value:.1f}" if value is not None else f"  {name}: 빈 픽셀")
    if None in saved.values():
        print("빈 픽셀인 곳이 있습니다. 화면에 작업대만 들어오게 카메라 각도를 맞추거나, 반사가 심한 바닥에는 무광 판을 깔고"
              f" {FLOOR}를 지운 뒤 다시 실행하세요.")
    (SAVE_DIR / "floor_points.json").write_text(json.dumps(saved, indent=2))
    depths = [v for v in saved.values() if v is not None]
    if depths:
        print(f"다섯 곳의 최대 − 최소: {max(depths) - min(depths):.1f} mm (작업대가 카메라와 나란하지 않으면 커진다)")
    tape, center = TAPE_CENTER_MM, saved["center_mm"]
    if tape is None:
        print("submit.py의 TAPE_CENTER_MM에 줄자로 잰 가운데 거리를 넣고 다시 실행하면 가운데 depth와의 차이를 출력한다.")
    elif center is not None:
        print(f"가운데 depth − 줄자: {center - tape:+.1f} mm")


def main() -> None:
    from mecheye.area_scan_3d_camera import Camera
    from mecheye.area_scan_3d_camera_utils import find_and_connect

    camera = Camera()
    if not find_and_connect(camera):
        return
    SAVE_DIR.mkdir(exist_ok=True)
    try:
        exposure, smoothing = read_setting(camera)
        print("카메라 지금 설정 — 3D 노출 (ms):", exposure, "/ 표면 평활화:", smoothing)
        setting = {"exposure_ms": exposure, "surface_smoothing": smoothing}
        (SAVE_DIR / "camera_setting.json").write_text(json.dumps(setting, indent=2, ensure_ascii=False), encoding="utf-8")
        print("저장:", SAVE_DIR / "camera_setting.json")
        # 바닥 파일이 있는지 묻는다
        if not FLOOR.exists():
            input("작업대 위를 모두 치우고 Enter > ")
            shot = capture(camera)
            if shot is None:
                return
            cv2.imwrite(str(FLOOR), shot[1])  # float32 그대로 저장 (mm 값 보존)
            print("저장:", FLOOR)
        else:
            print("찍어 둔 바닥을 쓴다:", FLOOR)
        print_floor(cv2.imread(str(FLOOR), cv2.IMREAD_UNCHANGED))
        input("물체를 서로 떨어뜨려 놓고 Enter > ")
        shot = capture(camera)
        if shot is None:
            return
        cv2.imwrite(str(SAVE_DIR / "scene_color.png"), shot[0])
        cv2.imwrite(str(SAVE_DIR / "scene_depth.tiff"), shot[1])
        print("저장:", SAVE_DIR / "scene_color.png", SAVE_DIR / "scene_depth.tiff")
    finally:
        camera.disconnect()


if __name__ == "__main__":
    main()
