"""D3 실습 2 — 빈 작업대를 한 번 찍고, 물체를 바꿔 놓을 때마다 한 장씩 찍어 저장한다.

D1 5_capture_series.py처럼 번호를 붙여 저장하되 Enter를 누를 때마다 한 장씩 찍고, D2 1_capture_pair.py의 바닥 찍기를 더했다.
실행: python 1_capture_shots.py
      python 1_capture_shots.py new   처음부터 다시 찍는다(카메라 위치가 바뀌었을 때). 옛 사진과 빈 작업대 사진,
                                      그 사진으로 만든 blobs, labels, excluded, review 폴더를 지우고 000번부터 찍는다
조작: 물체를 바꿔 놓고 Enter = 한 장 촬영·저장, q 입력 후 Enter = 종료
결과: captures/floor_depth.tiff (처음 한 번), captures/color_000.png, captures/depth_000.tiff, ...
- 촬영은 조에서 노트북 한 대로만 한다. 노트북마다 찍으면 사진 번호가 겹친다.
- new 없이 다시 실행하면 이어지는 번호로 찍는다.
- 한 장을 찍는 데 약 7초 걸린다(실제 장비 측정 6.6초). 그동안 손이 작업대에 있으면 손이 contour로 잡힌다.
"""

import shutil
import sys
from pathlib import Path

import cv2
from mecheye.area_scan_3d_camera import Camera, Frame2DAnd3D
from mecheye.area_scan_3d_camera_utils import find_and_connect
from mecheye.shared import show_error

SAVE_DIR = Path("captures")
FLOOR = SAVE_DIR / "floor_depth.tiff"
DERIVED_DIRS = [Path("blobs"), Path("labels"), Path("excluded"), Path("review")]  # 사진으로 만든 결과. 사진을 다시 찍으면 쓸 수 없다

def clear_old() -> bool:
    """옛 사진과 그 사진으로 만든 결과를 지운다. y를 입력하지 않으면 지우지 않고 False. 연습 파일(captures/sample)은 그대로 둔다."""
    shots = [p for p in (FLOOR, *SAVE_DIR.glob("color_*.png"), *SAVE_DIR.glob("depth_*.tiff")) if p.exists()]
    folders = [d for d in DERIVED_DIRS if d.exists()]
    if not shots and not folders:
        return True
    print(f"지울 것: {SAVE_DIR.as_posix()} 폴더의 사진 파일 {len(shots)}개, 폴더 {', '.join(d.as_posix() for d in folders) or '없음'}")
    if input("지우고 000번부터 다시 찍으려면 y 입력 후 Enter > ").strip().lower() != "y":
        return False
    for p in shots:
        p.unlink()
    for d in folders:
        shutil.rmtree(d)
    return True

def capture(camera: Camera):
    """컬러와 depth를 한 번 찍는다. 한 번에 약 7초 걸린다. 실패하면 None."""
    print("촬영 중 (약 7초). 저장 줄이 나올 때까지 작업대에서 손을 떼고 물체를 건드리지 않는다")  # 손이 찍히면 contour로 잡힌다
    frame = Frame2DAnd3D()
    status = camera.capture_2d_and_3d(frame)
    if not status.is_ok():
        show_error(status)
        return None
    color = frame.frame_2d().get_color_image().data()  # H x W x 3, uint8 (BGR)
    depth = frame.frame_3d().get_depth_map().data()  # H x W, float32, 단위 mm
    return color, depth


def main() -> None:
    if sys.argv[1:] not in ([], ["new"]):
        raise SystemExit(f"'{' '.join(sys.argv[1:])}'는 쓸 수 없다. 이어 찍기는 python 1_capture_shots.py, 처음부터 다시 찍기는 python 1_capture_shots.py new")
    if sys.argv[1:] == ["new"] and Path.cwd().resolve() != Path(__file__).resolve().parent:  # 다른 폴더의 labels 등을 지우지 않게
        raise SystemExit("터미널이 code/D3 폴더가 아닙니다. cd code/D3로 옮긴 뒤 다시 실행하세요.")
    camera = Camera()
    if not find_and_connect(camera):
        return
    SAVE_DIR.mkdir(exist_ok=True)
    try:
        if sys.argv[1:] == ["new"] and not clear_old():  # 카메라가 연결된 뒤에 지운다. 연결에 실패하면 옛 결과가 남는다
            print("지우지 않았습니다. 이어 찍으려면 new 없이 실행하세요.")
            return
        if not FLOOR.exists():
            input("작업대 위를 모두 치우고 Enter > ")
            shot = capture(camera)
            if shot is None:
                return
            cv2.imwrite(str(FLOOR), shot[1])  # float32 그대로 저장 (mm 값 보존)
            print("저장:", FLOOR)
        index = len(list(SAVE_DIR.glob("color_*.png")))  # 이미 찍은 장수 다음 번호부터
        while input(f"[{index:03d}] 물체를 바꿔 놓고 Enter, 끝내려면 q > ").strip().lower() != "q":
            shot = capture(camera)
            if shot is None:
                continue
            cv2.imwrite(str(SAVE_DIR / f"color_{index:03d}.png"), shot[0])
            cv2.imwrite(str(SAVE_DIR / f"depth_{index:03d}.tiff"), shot[1])
            print("저장:", f"color_{index:03d}.png, depth_{index:03d}.tiff")
            index += 1
    finally:
        camera.disconnect()


if __name__ == "__main__":
    main()
