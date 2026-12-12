"""D2 실습 1 — D1에서 고른 카메라 설정을 적용하고, 빈 작업대(바닥)와 물체를 놓은 장면을 찍어 저장한다.

실행: python 1_capture_pair.py
연습: python 1_capture_pair.py sample   (카메라 없이. D1_CHOSEN 폴더의 파일만 점검하고(없어도 멈추지 않는다) 카메라 연결·설정·촬영은 건너뛴다)
- 맨 위 D1_CHOSEN에 D1 실습 4~5에서 비교한 폴더 중 우리 조가 고른 것을 적는다. 카메라에 연결하기 전에 그 폴더의
  series.json(3D 노출 시간, 표면 평활화)과 jitter.json(노이즈)을 읽고, 카메라에 같은 3D 노출과 표면 평활화를 적용한다.
  D1 파일이 없거나 값이 빠졌으면 경고만 하고 카메라의 지금 설정을 그대로 쓴다(camera_setting.json의 source는 "D1 값 없음", sigma_mm은 null). 설정 적용에 실패하면 멈춘다.
  D1 5_capture_series.py와 같은 SDK 호출이다. D1과 달리 찍은 뒤 원래 값으로 되돌리지 않는다. 이후 실습이 같은 설정으로 찍기 때문이다.
- captures/floor_depth.tiff가 없으면 빈 작업대를 먼저 찍고, 이어서 물체 장면을 찍는다
- 있으면 물체 장면만 찍는다 (찍어 둔 바닥을 계속 쓴다)
- 실행할 때마다 바닥 depth를 네 구석과 가운데에서 출력하고 captures/floor_points.json에 저장한다.
  다섯 곳의 최대 − 최소와, submit.py의 TAPE_CENTER_MM(줄자로 잰 가운데 거리)과 가운데 depth의 차이도 출력한다.
카메라나 작업대가 움직였으면 captures/floor_depth.tiff를 지우고 다시 실행한다.
결과: captures/camera_setting.json(찍은 설정과 D1 노이즈), captures/floor_depth.tiff, captures/scene_color.png, captures/scene_depth.tiff, captures/floor_points.json
"""

import json
import sys
from pathlib import Path

import cv2
import numpy as np

from submit import TAPE_CENTER_MM

D1_CHOSEN = "../D1/captures/exp_a"  # 우리 조가 D1에서 고른 폴더. 조원과 정해 폴더 이름(exp_a, exp_b …)을 바꾼다
PRACTICE = len(sys.argv) > 1 and sys.argv[1] == "sample"  # 카메라 없이 D1_CHOSEN 폴더만 점검한다

SAVE_DIR = Path("captures")
FLOOR = SAVE_DIR / "floor_depth.tiff"
# 바닥 depth를 읽을 다섯 곳. (세로, 가로) 위치를 화면 크기의 비율로 적었다
POINTS = {"왼쪽 위": (0.05, 0.05), "오른쪽 위": (0.05, 0.95), "가운데": (0.5, 0.5),
          "왼쪽 아래": (0.95, 0.05), "오른쪽 아래": (0.95, 0.95)}
# floor_points.json에 쓰는 이름. POINTS와 같은 순서다
POINT_KEYS = ("left_top", "right_top", "center", "left_bottom", "right_bottom")
SMOOTHING_WORDS = ["off", "weak", "normal", "strong"]  # SDK 값 0~3 순서. D1 series.json에는 Off, Weak, Normal, Strong으로 적혀 있다


def read_json(path: Path) -> dict | None:
    """json 파일을 읽는다. 파일이 없거나 읽지 못하면 None."""
    try:
        return json.loads(path.read_text(encoding="utf-8"))
    except (OSError, ValueError):
        return None


def read_d1(folder: Path) -> dict:
    """D1 폴더의 series.json(노출, 평활화)과 jitter.json(노이즈)을 읽는다. 없거나 값이 빠진 것은 경고만 하고 None으로 둔다."""
    series, jitter = read_json(folder / "series.json"), read_json(folder / "jitter.json")
    exposure = series.get("exposure_ms") if series else None
    smoothing = series.get("surface_smoothing") if series else None
    if not exposure or str(smoothing).lower() not in SMOOTHING_WORDS:
        print(f"경고: {folder / 'series.json'}이 없거나 3D 노출·표면 평활화 값이 없습니다. D1 설정은 적용하지 않고 카메라의 지금 설정을 그대로 씁니다.")
        exposure = smoothing = None
    sigma = jitter.get("median_mm") if jitter else None
    if sigma is None:
        print(f"경고: {folder / 'jitter.json'}이 없거나 노이즈 값(median_mm)이 없습니다. D1 노이즈 없이 진행합니다(바닥 노이즈 예측은 건너뛰고 잰 값만 씁니다).")
    return {"exposure_ms": exposure, "surface_smoothing": smoothing, "sigma_mm": sigma, "d1_jitter": jitter}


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


def same_list(a: list[float] | None, b: list[float]) -> bool:
    """a가 있고 b와 같은 개수·같은 값(ms)이면 True."""
    return a is not None and len(a) == len(b) and all(abs(x - y) < 1e-6 for x, y in zip(a, b))


def apply_setting(camera, d1: dict) -> bool:
    """D1에서 고른 3D 노출과 표면 평활화를 카메라에 적용하고 다시 읽어 확인한다. 확인하지 못하면 False. D1 5_capture_series.py와 같은 호출이다.

    D1 값이 없으면(None) 바꾸지 않고 카메라의 지금 값을 읽어 d1에 적어 둔다.
    """
    from mecheye.area_scan_3d_camera import (
        PointCloudSurfaceSmoothing,
        Scanning3DExposureSequence,
    )
    from mecheye.shared import show_error

    user_set = camera.current_user_set()
    exposure, smoothing = read_setting(camera)
    print("카메라 지금 값 — 3D 노출 (ms):", exposure, "/ 표면 평활화:", smoothing)
    want_e, want_s = d1["exposure_ms"], d1["surface_smoothing"]
    if want_e is None:
        d1["exposure_ms"], d1["surface_smoothing"] = exposure, smoothing
        return True
    print("D1에서 고른 값 — 3D 노출 (ms):", want_e, "/ 표면 평활화:", want_s)
    if not same_list(exposure, want_e):
        status = user_set.set_float_array_value(Scanning3DExposureSequence.name, want_e)
        if not status.is_ok():
            show_error(status)
    if smoothing != want_s:
        status = user_set.set_enum_value(PointCloudSurfaceSmoothing.name, getattr(PointCloudSurfaceSmoothing, f"Value_{want_s.capitalize()}"))
        if not status.is_ok():
            show_error(status)
    exposure, smoothing = read_setting(camera)
    d1["exposure_ms"], d1["surface_smoothing"] = exposure, smoothing  # camera_setting.json에는 카메라에서 다시 읽은 값을 남긴다
    ok = same_list(exposure, want_e) and smoothing == want_s
    print("적용한 뒤 — 3D 노출 (ms):", exposure, "/ 표면 평활화:", smoothing, "→", "D1과 같다" if ok else "D1과 다르다")
    return ok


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
    d1 = read_d1(Path(D1_CHOSEN))  # 카메라에 연결하기 전에 D1 폴더부터 확인한다. 값이 없어도 멈추지 않는다
    has_d1 = d1["exposure_ms"] is not None
    print(f"D1에서 고른 폴더: {D1_CHOSEN} (3D 노출 {d1['exposure_ms']} ms, 표면 평활화 {d1['surface_smoothing']}, 노이즈 중앙값 {d1['sigma_mm']} mm)")
    if PRACTICE:
        print("카메라 없이 연습: D1 파일 점검만 했습니다. 카메라 연결, 설정 적용, 촬영, camera_setting.json 저장은 건너뜁니다.")
        return
    from mecheye.area_scan_3d_camera import Camera
    from mecheye.area_scan_3d_camera_utils import find_and_connect

    camera = Camera()
    if not find_and_connect(camera):
        return
    SAVE_DIR.mkdir(exist_ok=True)
    try:
        if not apply_setting(camera, d1):
            print("카메라 설정을 D1에서 고른 값으로 맞추지 못했습니다. 촬영하지 않습니다. Mech-Eye Viewer에서 위 값으로 직접 맞추거나 강사에게 알려 주세요.")
            return
        d1["source"] = D1_CHOSEN if has_d1 else "D1 값 없음"
        (SAVE_DIR / "camera_setting.json").write_text(json.dumps(d1, indent=2, ensure_ascii=False), encoding="utf-8")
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
