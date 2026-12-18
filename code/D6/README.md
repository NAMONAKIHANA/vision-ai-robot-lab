# D6 · 2단계 좌표변환

> 오늘 먼저: 카메라는 로봇 손목에 달려 있다(eye-in-hand). 앞 교과목에서 받은 손-눈 보정 결과 `eye_in_hand.json`을 `code/D6`에 둔다. 카메라를 작업대 위에 고정한 뒤(eye-to-hand)에는 [고정 카메라를 설치한 뒤](#고정-카메라를-설치한-뒤)부터 본다.

D5의 target.json에는 픽셀 (u, v)와 depth Z가 있다. 오늘은 이 값을 카메라 좌표로, 다시 로봇 베이스 좌표로 바꿔 base_target.json에 저장한다. 그 좌표로 로봇 끝단(로봇 손목 끝, 그리퍼가 붙는 점. TCP라고도 한다)을 물체 위로 띄우는 높이(CLEARANCE_MM)까지 보내고 오차를 잰다. 로봇은 내려가지 않는다.

D9 시연에서 2단계 좌표변환은 오늘 만든 `2_to_base.py`와 robot.json을 쓴다.

오늘은 오차를 mm로 잰다. 끝단이 물체 중심에서 벗어난 5회 오차를 `captures/mm_error.json`으로, 목표에 더할 보정값을 `offset.json`으로 남긴다. D7 이후가 `offset.json`을 읽고, D9는 최종 위치 오차를 같은 모양의 파일로 남겨 D2 → D5 → D6 → D7 → D9의 mm 오차를 한 줄로 이어 본다.

용어:

- 베이스: 로봇이 바닥에 고정된 몸통이다. 베이스 좌표는 베이스 위의 한 점을 원점으로 잰 X, Y, Z(mm)다.
- 카메라 좌표: 카메라 렌즈 중심을 원점으로 잰 X, Y, Z(mm)다. Z는 카메라가 바라보는 방향이다.
- 내부 파라미터: 카메라마다 정해진 값이다. fx, fy는 초점거리(px), cx, cy는 렌즈 중심이 비치는 픽셀이다.
- extrinsic(외부 파라미터): 카메라가 로봇 베이스에서 어디에(위치 t) 어떻게(방향 R) 놓였는지를 4×4 행렬로 쓴 것이다. 4×4 행렬의 왼쪽 위 3×3이 방향 R, 오른쪽 열의 위 3개가 위치 t(이동 성분, mm)다.
- `T_a_b`: b 좌표계의 점을 a 좌표계로 바꾸는 4×4 행렬이다. `@`는 행렬 곱이다. T_base_cam은 카메라 좌표를 베이스 좌표로 바꾼다.
- 손-눈 보정: 카메라가 로봇 손목(플랜지)의 어디에 어떤 방향으로 달렸는지 미리 구한 일이다(카메라가 로봇과 함께 움직이는 eye-in-hand 방식). 앞 교과목에서 이미 했고 그 결과가 `eye_in_hand.json`이다.
- 홈 포즈: 사진을 찍는 로봇 자세다. 카메라가 작업대를 수직으로 내려다본다(아래 「홈 포즈와 `1_save_home.py`」).
- 작업 범위(`workspace_mm`): 끝단이 움직여도 되는 X, Y, Z 구간이다. 로봇이 닿는 범위가 아니다.
- 띄우는 높이(`CLEARANCE_MM`): 물체의 가장 높은 곳 위로 끝단을 띄우는 높이다. 최저 허용 높이(`z_min_mm`): 끝단이 내려가도 되는 가장 낮은 Z다. 공구를 달면(`tool_offset_mm` > 0) 공구 끝 기준이다.

2부 · 비전알고리즘 기반 로봇 어플리케이션 · 12/18(금)

## 실습 진행 방식

실습마다 이 순서로 한다.

1. **t파일**(`t01`\~`t28`): 빈칸 `____` 한 곳을 채우고 실행한다. 카메라와 로봇 없이 된다. `t18`\~`t27`은 선택이다. 그중 `t22`\~`t27`은 [심화 실습](#심화-실습)에서 문제를 골라 푼다.
2. **실행 파일**(`2_`\~`6_`): t파일에서 채운 줄을 이어 우리 조 target.json과 조 파일로 돌린다. 빈칸과 실행 방법은 실습 표에 있다.
3. **실물 측정**: 우리 조 값으로 직접 계산해 화면 출력과 맞춰 본다. 로봇 없이 풀 수 있다.
4. 실습실에서는 `python submit.py`로 해당 실습의 「통과」 여부를 본다. **연습만 했다면 「남은 항목 20개」가 정상이다.** 조 파일과 측정값이 없으면 연습 결과(`sample`)와 연습 로봇 이동만으로는 한 항목도 통과하지 못한다. 대신 표의 실행 결과와 내 출력을 비교한다.

- 로봇이 움직이는 단계는 이동 전에 출력되는 「목표」 줄을 먼저 보고, 검사 통과 후, 비상정지 옆 사람 확인 후에만 움직인다. 차례를 기다리는 조원은 t파일과 실물 측정을 한다.
- 조 파일 3개(intrinsics.json, T_base_cam.json, robot.json)는 조가 같은 값으로 맞춰 쓴다. 로봇이 움직이는 동안 한 사람은 비상정지 옆에서 다른 일을 하지 않고 지켜본다.
- 필수 단계를 표 순서대로 모두 끝낸 조는 표의 「더 해 보기」 행을 하고, 그래도 남으면 실습 끝의 「도전」을 한다.
- 시간이 모자라면 로봇 차례가 필요한 행(`real` 이동)과 `submit.py` 맨 위 값 넣기를 먼저 한다. t파일과 실물 측정은 로봇이 움직이는 동안 비상정지를 맡지 않은 조원이 한다.
- AI를 써도 된다. 실물 측정 값은 직접 잰다.

## 고정 카메라를 설치한 뒤

이 문서는 카메라가 로봇 손목에 달린 지금 배치(eye-in-hand) 기준으로 쓰여 있다. 카메라를 작업대 위에 고정하면(eye-to-hand) 아래 표의 오른쪽 열로 바꿔 읽고, 바로 아래 「카메라를 다시 설치한 뒤 다시 할 일」을 한 다음 실습 1부터 다시 한다.

카메라 보정은 두 방식 모두 필요하다. 손목 카메라의 보정(카메라 → 플랜지를 구하는 손-눈 보정)은 앞 교과목에서 이미 했고 그 결과가 `eye_in_hand.json`이다. 고정 카메라의 보정(카메라 → 베이스)은 카메라를 설치한 뒤 조가 직접 한다.

| 항목 | 지금: 손목 카메라 (eye-in-hand) | 설치한 뒤: 고정 카메라 (eye-to-hand) |
|---|---|---|
| 카메라 보정 | 이미 했다. 결과는 `eye_in_hand.json`의 `T_flange_cam`(카메라 → 플랜지) | 조가 직접 한다. 보정 보드를 로봇 플랜지에 달고 D9 앱 「카메라 보정」 탭에서 보드 값 저장 → 쌍 찍기 → 계산 → 저장을 한다(`code/D9/README.md` 「처음 한 번」 2\~5) |
| `T_base_cam.json` | `python 1_save_home.py real`이 만든다(`"setup": "eye_in_hand"`) | D9 앱이 저장한다(`"setup": "eye_to_hand"`). 그 전에 `code/D6`의 `eye_in_hand.json`을 지운다 |
| 홈 포즈 | 사진을 찍는 자세. 끝단이 수직이고 카메라가 작업대를 내려다본다 | 로봇 팔이 카메라 화면에 들어오지 않게 비켜 선 자세. 끝단이 수직이 아니어도 된다 |
| 홈 포즈를 바꾸면 | `T_base_cam.json`을 새로 만들고 D5 바닥 depth와 촬영부터 다시 한다 | 사진, 모델, `T_base_cam.json`은 그대로 쓴다. `python 1_save_home.py real`만 다시 실행한다 |
| 카메라를 건드리면 | 손-눈 보정부터 다시 한다. 강사에게 알린다 | 카메라 보정부터 다시 한다 |

- 손목 카메라로 만든 `T_base_cam.json`, 5회 오차, `offset.json`은 손목 카메라의 값이다. 고정 카메라 값과 섞어 쓰지 않는다.
- `code/D6`에 `eye_in_hand.json`과 고정 카메라로 만든 `T_base_cam.json`이 함께 있으면 `1_save_home.py real`은 아무것도 저장하지 않고 멈춘다. 지금 카메라 배치와 맞지 않는 쪽을 지운다.
- D9 점검은 `setup`이 `eye_to_hand`인 `T_base_cam.json`만 통과한다.

## 카메라를 다시 설치한 뒤 다시 할 일

카메라 위치가 바뀌면 전에 찍은 사진, 그 사진으로 학습한 모델, 빈 작업대 사진(`floor_depth.tiff`)이 새 화면과 맞지 않는다. 사진 찍기부터 검출 확인까지 아래 순서로 다시 한다. 촬영은 조에서 카메라를 연결한 노트북 한 대로 하고, 결과 폴더를 조원에게 나눈다. 찍는 동안 카메라와 작업대를 움직이지 않는다.

| 순서 | 할 일 | 폴더 | 명령 | 끝났는지 보는 곳 |
|---|---|---|---|---|
| 0 | 옛 결과 보관 | `code/D3`, `code/D4`, `code/D5` | 아래 「옛 결과 보관」 | `code/D3`과 `code/D5`에 `captures` 폴더가 없고 `code/D4`에 `model.pt`가 없다 |
| 1 | 사진 찍기 | `code/D3` | `python 1_capture_shots.py` | 빈 작업대를 먼저 찍어 `captures/floor_depth.tiff`가 생기고, 물체 사진이 `color_000.png`부터 저장된다 |
| 2 | contour 자르기 | `code/D3` | `python 2_crop_blobs.py` | `blobs` 폴더에 파일이 생긴다 |
| 3 | 라벨 붙이기 | `code/D3` | `python 3_label_blobs.py` | `labels` 폴더에 클래스별로 옮겨진다 |
| 4 | 라벨 점검 | `code/D3` | `python 4_review_labels.py` | `review` 그림에 다른 물체가 섞이지 않았다 |
| 5 | 학습 파일 내보내기 | `code/D4` | `python 1_export_dataset.py` | `dataset/export_report.json`이 생긴다 |
| 6 | 모델 학습 | `code/D4` | `python 2_train_maskrcnn.py` | 끝 줄이 `저장: model.pt`로 시작한다 |
| 7 | 검증용 사진으로 평가 | `code/D4` | `python 3_evaluate.py`, `python 3b_per_class.py` | `results/summary.txt`, `results/per_class.txt`와 `results` 그림 |
| 8 | 새 장면에서 검출 확인 | `code/D5` | `cp ../D4/model.pt .`, `python 1_capture_scene.py`, `python 2_pick_target.py`, `python 3_check_with_depth.py` | `captures/target.png`의 윤곽이 목표 물체와 맞고 `target.json`, `depth_check.csv`가 새로 저장된다 |
| 9 | D6 조 파일 | `code/D6` | 카메라 보정으로 새 `T_base_cam.json`을 만들어 실습 1의 1번부터 한다 | `python submit.py`의 「실습 1」 |

옛 결과 보관(0번). 옛 카메라 위치에서 만든 파일이 새 파일과 섞이지 않게 이름을 바꿔 둔다. `1_capture_shots.py`는 이미 찍은 장수 다음 번호부터 이어 찍고 `floor_depth.tiff`가 있으면 빈 작업대를 다시 찍지 않으므로, `captures` 폴더를 그대로 두면 옛 사진과 새 사진이 섞인다. 없는 파일은 오류가 나와도 넘어간다.

```bash
cd code/D3
mv captures captures_old
mv blobs blobs_old
mv labels labels_old
mv excluded excluded_old
mv review review_old
cd ../D4
mv model.pt model_old.pt
mv results results_old
mv error_cases.csv error_cases_old.csv
mv dataset dataset_old
cd ../D5
mv captures captures_old
mv model.pt model_old.pt
```

- 1번: 사진 장수와 놓는 방법은 D3 README 「실습 2. 사진 찍기」와 같다. Enter를 누를 때마다 한 장(약 7초)이고 q로 끝낸다.
- 2번: `find_objects.py`의 H_MIN, MIN_AREA는 그대로 둔다. 자른 contour가 물체와 맞지 않을 때만 `python 2a_decide_hmin.py`로 H_MIN을 다시 정한다(D3 README 실습 3).
- 7번: 틀린 검출이 많으면 D4 README 「틀린 검출 줄이기」의 표를 본다. `detector.py`의 SCORE_MIN은 `python 5_score_curve.py`로 다시 확인한다.
- 8번: `1_capture_scene.py`도 빈 작업대를 먼저 찍는다. 조에서 고른 `model.pt` 하나를 조원 모두의 `code/D5`에 둔다.
- 연습 파일(`captures/sample`)은 `captures`와 함께 옮겨진다. 연습이 필요하면 각 폴더에서 `python 0_make_sample.py`를 다시 실행한다.

## 목차

- [카메라를 다시 설치한 뒤 다시 할 일](#카메라를-다시-설치한-뒤-다시-할-일)
- [0. 준비](#0-준비)
- [실습 1. 내부 파라미터 저장하고 빈칸 1 채우기 (10:00–10:30)](#실습-1-내부-파라미터-저장하고-빈칸-1-채우기-10001030)
- [실습 2. 빈칸 2 채우고 검산하기 (11:00–11:45)](#실습-2-빈칸-2-채우고-검산하기-11001145)
- [실습 3. 연습 로봇으로 거부를 확인하고 첫 이동 (13:25–14:25)](#실습-3-연습-로봇으로-거부를-확인하고-첫-이동-13251425)
- [실습 4. 물체 자리를 바꿔 5회 오차 측정 (15:00–15:45)](#실습-4-물체-자리를-바꿔-5회-오차-측정-15001545)
- [실습 5. 오차 원인 정리하고 결과 보고 (16:00–17:20)](#실습-5-오차-원인-정리하고-결과-보고-16001720)
- [활동 A1. 오차 결과 정리 (17:20–17:40)](#활동-a1-오차-결과-정리-17201740)
- [심화 실습](#심화-실습) (선택, 6개)
- [정리](#정리)
- [잘 안 될 때](#잘-안-될-때)
- [마무리](#마무리)

## 0. 준비

10:00 실습 1을 시작하기 전에 끝낸다.

### 폴더 배치

1. 저장소 폴더(D1에서 `git clone`으로 받은 폴더)에서 `git stash` → `git pull` → `git stash pop` 순서로 강사가 고친 내용을 받는다. 앞 날 빈칸을 채운 파일이 있을 때 `git pull`만 하면 「Your local changes … would be overwritten」을 띄우고 멈추기 때문이다. 고친 파일이 없는 날에는 `git stash`가 「No local changes to save」, `git stash pop`이 「No stash entries found」라고 나오는데 오류가 아니다. 무시하고 다음 줄로 간다. 자세한 방법은 저장소 맨 위 README.md에 있다. code/D6은 code/D5 옆에 이미 있다. 2_to_base.py는 ../D5/target.json을 읽는다. 연습(`python 2_to_base.py sample`)은 ../D5/captures/sample/target.json을 읽는다.

```text
code/
  D5/   2_pick_target.py, target.json …
  D6/   2_to_base.py, 0_make_sample.py, 1_save_intrinsics.py, 1_save_home.py, robot_io.py, 3_move_above.py, robot_template.json
        t01_pixel_x.py ~ t28_base_angle.py 짧은 연습 파일, 빈칸 1곳씩
        4_fault_inject.py, 5_make_offset.py, 6_error_map.py   고장 넣기, 오차 파일·보정값, 오차 지도
        offset.json   5_make_offset.py가 만든 보정값 (D7이 읽는다)
        submit.py      제출 확인. 자로 잰 값과 통과 기준을 넣는 곳 (5_make_offset.py, 6_error_map.py도 이 변수를 읽는다)
```

> 참고: 연습 target.json이 없으면 D5 폴더에서 `python 0_make_sample.py`, `python 2_pick_target.py sample`로 연습 target.json(`code/D5/captures/sample/target.json`)을 먼저 만든다. 실제 D5 `target.json`은 건드리지 않는다. code/D3이 code/D5 옆에 있어야 하고, code/D5에 model.pt가 있어야 한다. model.pt는 D4에서 만든 것이거나 강사가 나눠 주는 예비 파일이고, 받은 파일은 code/D5 폴더에 `model.pt`라는 이름으로 둔다. model.pt를 끝내 못 받았으면 `2_pick_target.py`를 돌릴 수 없다. 이때 연습은 먼저 `code/D5`에서 `python 0_make_sample.py`를 실행해 연습 장면 사진(`captures/sample/scene_depth.tiff` 등)을 만든다(model.pt 없이 된다). 그다음 `code/D5/README.md`의 「실습 3. 빈칸 2 채우고 target.json 만들기」 안 「실행 결과」에 있는 「target.json 예시」 JSON을 그대로 `code/D5/captures/sample/target.json`으로 저장한 뒤(`captures/sample` 폴더가 없으면 만든다), 이 README의 실습 1(D6 폴더의 `0_make_sample.py`)부터 `python 2_to_base.py sample`로 이어 간다. 그 예시는 D5 연습 장면 0번 값이라 이 README의 연습 숫자(34.4, 423.8 등)와 같다. 실습실 로봇에 쓸 target.json은 이 방법으로 만들 수 없으니 model.pt와 함께 강사에게 받는다.

> 준비: 오늘 코드는 numpy를 쓴다. `import numpy`에서 멈추면 `python -m pip install numpy`를 실행한다. D1에서 Python 3.11을 따로 깔았다면 `python`을 `py -3.11`로 바꿔 `py -3.11 -m pip install numpy`로 실행한다. D5 연습 target.json을 만들려면 torch도 필요하다. D4에서 쓴 설치 줄은 `python -m pip install torch torchvision --index-url https://download.pytorch.org/whl/cu128`이다.

> 참고: 오늘 쓰는 조 파일 3개(intrinsics.json, T_base_cam.json, robot.json)의 연습 파일은 `python 0_make_sample.py`가 만든다. 실습실 값은 intrinsics.json은 `1_save_intrinsics.py`가 만들고, **T_base_cam.json은 `eye_in_hand.json`을 `code/D6`에 두고 실습 1 순서 4의 `python 1_save_home.py real`로 만들고, robot.json도 같은 `python 1_save_home.py real`이 `robot_template.json`으로 만든다.** robot.json의 홈 포즈는 홈 포즈에 서 있는 로봇에서 `python 1_save_home.py real`이 채운다(실습 1). 값을 모르면 추측해 넣지 말고 강사에게 묻는다. `robot_template.json`에는 실습실 로봇 IP(192.168.3.10), 속도 상한, 제한 시간, 그리퍼 길이만 들어 있고 나머지 칸은 `1_save_home.py real`이 채운다.

### 오늘 확인받을 것

오늘 산출물은 `python submit.py`가 알려 준다. 파일 목록을 따로 외우지 않는다. 스크립트는 반드시 `cd code/D6`로 이동한 폴더에서 실행한다.

1. 실습이 끝날 때마다 `python submit.py`를 실행한다.
2. 「없음」·「범위 밖」으로 나온 항목은 그 줄에 적힌 파일을 만들거나 값을 고친다.
3. 마지막 줄이 「모두 통과」면 오늘 제출이 끝난다. 「남은 항목 N개」면 2로 돌아간다.

파일은 스크립트가 `captures/`와 `code/D6`에 저장한다. 손으로 넣는 값(`ERROR_DX_MM`, `ERROR_DY_MM`, `PASS_LIMIT_MM`, `HEIGHT_RULER_MM`, `REPEAT_DX_MM`, `REPEAT_DY_MM`, `LOW_DX_MM`, `LOW_DY_MM`, `OFFSET_DX_MM`, `OFFSET_DY_MM`)만 `submit.py` 맨 위 변수에 숫자로 넣는다. 오늘 로봇은 물체 위 띄우는 높이까지만 가고 내려가지 않는다.

> 통과 기준(`PASS_LIMIT_MM`)은 강사가 칠판에 적는다.

`submit.py`는 파일이 있는지, 넣은 값이 범위 안인지를 본다. 실물 측정의 손계산, 첫 이동 사진에서 끝단이 물체 위에 서 있는지는 보지 않는다. 그건 강사가 조를 돌며 본다. 「통과(기준 초과 있음)」, 「통과(높이 차 큼)」, 「통과(방향 확인)」도 통과로 센다. 까닭은 직접 찾는다.

## 실습 1. 내부 파라미터 저장하고 빈칸 1 채우기 (10:00–10:30)

목표: 픽셀 (u, v)와 depth Z로 카메라 좌표 (X, Y, Z)를 구하고, 손계산과 맞춰 본다. 홈 포즈를 저장해 `T_base_cam.json`을 만든다.

시간: 필수 31분 / 전체 36분

| 순서 | 파일 | 난이도 | 빈칸 | 진행 체크포인트 | 분 |
|---|---|---|---|---|---|
| 1 | 앞 교과목에서 받은 `eye_in_hand.json`, `robot_template.json`, `0_make_sample.py`, `1_save_intrinsics.py`, `1_save_home.py` | — | — | `intrinsics.json`, `T_base_cam.json`, `robot.json`이 `code/D6`에 있다. `1_save_home.py` 끝 줄이 「저장: robot.json (home_joints_deg, home_tool_pose)」다. 실습실 `real`은 그 뒤에 「저장: T_base_cam.json (손목 카메라, setup eye_in_hand)」 줄이 더 나온다 | 5 |
| 2 | `t01_pixel_x.py` | 2 | X 식 (u, cx, Z, fx) | 첫 줄이 `u 452.9 → X  -34.4 mm`, 마지막 줄이 `u 827.1 → X   34.4 mm`다 (u가 cx 640보다 작으면 X가 음수, 크면 양수) | 3 |
| 3 | `t03_intrinsics_check.py` | 2 | 값이 0 이하인지 묻기 | 「정상: True」, 「fx가 0: False」, 「cy가 비었음: False」 세 줄이 나온다 | 3 |
| 4 | `t14_mm_per_px.py` | 2 | px · Z / fx | `5 px, 연습 Z: 0.9 mm`와 마지막 줄 `30 px, 연습 Z: 5.5 mm`가 나온다 | 3 |
| 5 | `2_to_base.py` 빈칸 1 | 5 | Y 식 (v, cy, Z, fy). 바로 위 X 줄과 같은 모양이다 | 출력의 `카메라 좌표 (mm)` 줄이 `X    34.4  Y    26.2  Z   332.7`이고 손계산 Y와 0.1 mm 안에서 같다. 그다음 줄에서 NameError가 나는 것은 빈칸 2가 남아서다 | 3 |
| 6 | 손계산 | — | 아래 「손계산 확인」 | 우리 조 X, Y 손계산 값이 출력과 0.1 mm 안에서 같다 | 3 |
| 7 | 실물 측정 | — | 아래 「실물 측정: 우리 조 물체의 X, Y 부호」 | 먼저 말한 X, Y 부호 두 개가 출력의 부호와 같다 | 3 |
| 8 | 실물 측정 2 | — | 아래 「실물 측정 2: 검출 오차를 mm로」 | 「D5 평균 오차 a mm는 약 b px이고 … c mm 틀린다」의 a, b, c를 화면의 값으로 말할 수 있다 | 5 |
| 9 | 체크포인트 확인 | — | `python submit.py`를 실행한다. 강사가 조를 돌며 위 화면을 본다 | `python submit.py`의 「실습 1」 항목이 모두 「통과」다. 위 1\~8의 체크포인트가 모두 화면에 있다 | 3 |

> 참고: 1번에서 카메라를 연결한 노트북 한 대가 `1_save_intrinsics.py`를 실행하는 동안, 나머지 조원은 2번 `t01_pixel_x.py`를 먼저 시작한다. 4번 `t14_mm_per_px.py`는 로봇과 카메라 없이 하므로 기다리는 조원이 먼저 풀어도 된다. 홈 포즈 저장(`1_save_home.py real`)도 조에서 노트북 한 대가 하고 결과 파일을 나눈다.

> 참고: 연습 파일은 실습실 카메라(NANO-GL)를 따라 만들었다. 카메라는 작업대 위 355 mm에서 아래를 보고(연습 물체 윗면까지 Z 332.7 mm), fx가 1811.6 px이라 1 px가 약 0.18 mm(Z 332.7)\~0.20 mm(Z 358)다. 5 px 검출 오차는 약 0.9 mm다(t14). 실습실의 cx, cy와 작업대 높이는 연습 값(640, 512, 바닥 depth 342\~374 mm)과 조금 다를 수 있다 [추정].

예제 코드: `0_make_sample.py`, `1_save_intrinsics.py`, `2_to_base.py`

### 주요 함수와 역할

- `main()` (0_make_sample.py): 카메라와 로봇 없이 연습할 intrinsics.json, T_base_cam.json, robot.json을 만든다. 세 파일에 practice가 true로 붙고, practice가 false인 실습실 값 파일이 이미 있으면 덮어쓰지 않는다.
- `main()` (1_save_intrinsics.py): 실습실 Mech-Eye에서 depth map의 내부 파라미터 fx, fy, cx, cy를 읽어 intrinsics.json에 저장한다.
- `main()` (1_save_home.py): 지금 로봇의 끝단 위치·자세와 관절값을 읽어(상태만 읽는다. 로봇은 움직이지 않는다) robot.json에 홈 포즈(`home_joints_deg`, `home_tool_pose`)로 저장한다. `real`이고 `code/D6`에 `eye_in_hand.json`이 있으면 끝단이 수직인지 확인한 뒤(2° 안) `T_base_cam = T_base_tool(홈 포즈) @ T_flange_cam`을 계산해 T_base_cam.json도 저장한다. 연습 실행은 T_base_cam.json을 만들지 않는다(연습 파일은 `0_make_sample.py`가 만든다).
- `load_intrinsics()` (2_to_base.py): intrinsics.json에서 fx, fy, cx, cy를 읽고 비었거나 0 이하면 멈춘다.
- `pixel_to_camera()` (2_to_base.py, 빈칸 1): 픽셀 (u, v)와 depth Z(mm)를 카메라 좌표 (X, Y, Z) mm로 바꾼다. X 줄은 주어져 있고 Y 줄을 채운다.
- `mask_points()` (2_to_base.py): D5 마스크(`target_mask.png`) 안에서 depth가 있는 픽셀을 모두 위치와 똑같이 픽셀 → 카메라 → 베이스로 바꾼다. 같은 픽셀의 빈 작업대 depth(`floor_depth.tiff`)도 바꿔 작업대 높이를 잰다. 연습에서 target.json에 mask가 없으면(model.pt 없이 D5 README 예시를 쓴 경우) 높이(빈 작업대 − 장면)로 그린 마스크를 쓰고, 실습실에서는 멈춘다.
- `summarize()`, `spread_yaw()` (2_to_base.py): 점들의 베이스 X, Y 중앙값이 물체 가운데, 베이스 Z 95% 백분위(`TOP_PCT`)가 가장 높은 곳이다. 방향은 베이스 XY에서 점들이 가장 길게 퍼진 쪽(주성분)이고, 퍼짐 비(긴 쪽 / 짧은 쪽)가 `ROUND_RATIO` 1.2보다 작으면 둥근 물체로 보고 `null`이다.
- `main()` (2_to_base.py): target.json을 읽어 한 점(D5 중심과 Z 중앙값)의 카메라·베이스 좌표와 점 전체의 결과를 출력하고 base_target.json에 저장한다.
- `t14_mm_per_px.py`: 검출 중심이 px만큼 틀렸을 때 카메라 X가 틀리는 양 `px · Z / fx`(mm)를 구한다. 빈칸은 이 한 줄이다.

### 홈 포즈와 `1_save_home.py`

카메라는 로봇 손목에 달려 있다(eye-in-hand). 로봇이 움직이면 카메라도 같이 움직인다. 그래서 D3 학습 사진, D4 모델, D5 바닥 depth와 장면 사진, 오늘 만드는 `T_base_cam`은 모두 **같은 로봇 자세**에서 찍고 계산한 것이어야 한다. 이 자세를 **홈 포즈**라고 부른다. 이동은 홈 포즈에서 시작하고, 끝나면 홈 포즈로 돌아온다.

> 참고: 다른 수업에서 잰 사례다(우리 사진이 아니다). 학습 사진을 찍은 자세(카메라가 31° 기울고 작업대에서 약 480 mm)와 다른 자세(수직, 350 mm)에서 검출 사진을 찍었더니 피규어 점수가 0.99에서 0.62로 떨어졌다. 자세가 다르면 같은 물체가 다르게 보이고, 그 자세의 T_base_cam도 다르다.

홈 포즈 조건:

- 끝단이 수직으로 아래를 본다(자세 rx 180, ry 0). 자세 rx, ry, rz는 베이스 X, Y, Z축 차례로 돈 각도(°)다. `1_save_home.py real`은 수직에서 2° 넘게 벗어나면 저장하지 않는다.
- 작업 범위가 카메라 화면에 다 들어온다.
- D5의 바닥 depth와 장면 사진을 찍은 자세와 같다. 다르면 물체 좌표가 틀리므로 D5 바닥 depth와 촬영부터 다시 한다. 코드는 이 차이를 잡지 못한다.
- 특이점에서 먼 자세다. 특이점은 팔이 일직선에 가깝게 펴져, 끝단을 직선으로 움직이려면 관절이 한꺼번에 크게 돌아야 하는 자세다.

홈 포즈가 작업 범위(`workspace_mm`) 밖이어도 오류가 아니다. 작업 범위 검사는 물체 위로 가는 이동에만 쓰고 홈 포즈에는 쓰지 않는다.

강사가 홈 포즈를 잡는 순서(수업 전에 한 번. 학생은 하지 않는다. 펜던트는 로봇을 조작하는 손에 드는 단말이다):

1. 펜던트로 끝단을 작업대 가운데 위로 옮기고 자세를 rx 180, ry 0(수직)으로 맞춘다.
2. Mech-Eye 화면으로 작업 범위가 다 보이는 높이로 맞춘다.
3. 팔이 일직선에 가깝지 않은지 본다. 가까우면 관절을 바꿔 다시 잡는다.
4. 그 자세 그대로 둔다. 조가 실습 1 순서 4에서 저장한다.

`python 1_save_home.py real`이 하는 일:

1. 로봇 상태만 읽는다. 로봇은 움직이지 않고 펜던트 스크립트도 필요 없다.
2. 끝단이 수직인지 확인한다(2° 안).
3. `T_base_cam = T_base_tool(홈 포즈) @ T_flange_cam`을 계산한다. T_base_tool은 홈 포즈의 끝단 위치·자세로 만든 4×4 행렬이고, T_flange_cam은 카메라 → 플랜지 4×4 행렬이다(`eye_in_hand.json`, 앞 교과목의 손-눈 보정 결과). 펜던트의 TCP 설정이 0이라 로봇이 보고하는 끝단 자세가 플랜지 자세다. 이름 `T_a_b`는 「b 좌표계의 점을 a 좌표계로 바꾸는 행렬」이라고 읽는다. T_base_cam은 카메라 좌표를 베이스 좌표로 바꾼다.
4. `robot.json`에 `home_joints_deg`(관절 6개)와 `home_tool_pose`(x, y, z, rx, ry, rz)를, `T_base_cam.json`에 계산한 행렬을 저장한다(`"setup": "eye_in_hand"`).

> 참고: 파일 짝이 맞지 않으면 아무것도 저장하지 않고 멈춘다. `eye_in_hand.json`과 고정 카메라로 만든 `T_base_cam.json`이 함께 있을 때, 그리고 손목 카메라로 만든 `T_base_cam.json`만 있고 `eye_in_hand.json`이 없을 때다(홈 포즈만 바뀌고 옛 행렬이 남는 것을 막는다).

홈 포즈를 바꾸거나 카메라를 건드리면 다시 해야 하는 것(그래서 수업 중에는 바꾸지 않는다):

| 바뀌는 것 | 다시 할 일 |
|---|---|
| D5 바닥 depth | 새 홈 포즈에서 D5 바닥을 다시 찍는다 |
| D3 학습 사진 | 새 홈 포즈에서 다시 찍는다 |
| D4 모델 | 새 사진으로 다시 학습한다 |
| T_base_cam | `python 1_save_home.py real`을 다시 실행한다. 카메라를 손목에서 뗐다 달았으면 손-눈 보정부터 다시 한다 |

### 순서

1. 실습실 파일 `eye_in_hand.json`을 `code/D6`에 둔다. 조에서 노트북 한 대가 받아 조원에게 나눈다. 연습만 하는 노트북은 이 단계를 건너뛰고 2번으로 간다.

- `eye_in_hand.json`: 앞 교과목에서 받은 손-눈 보정 결과다. 이 가운데 `T_flange_cam`(카메라 → 플랜지, 이동 성분 mm)만 쓴다. 4번의 `1_save_home.py real`이 이 값과 홈 포즈로 `T_base_cam.json`을 만든다. 그 보정을 한 로봇과 카메라에만 맞는다. 보정한 뒤 카메라를 손목에서 뗐다 다시 달았거나 다른 조 로봇의 파일이면 쓰지 않고 강사에게 알린다.
- `robot.json`: 받지 않는다. 4번의 `1_save_home.py real`이 `robot_template.json`(로봇 IP 192.168.3.10, 속도 상한 20 mm/s, 제한 시간 60 s, 그리퍼 길이 `tool_offset_mm` 237 mm)으로 만든다. 홈 포즈와 끝단이 아래를 보는 자세(`tool_rotation_deg`)는 로봇에서 읽어 채우고, 최저 높이(`z_min_mm`)와 작업 범위(`workspace_mm`)는 홈 포즈에서 찍은 빈 작업대 depth로 계산해 채운다.

> 참고: 우리 조 로봇 IP가 192.168.3.10이 아니면(펜던트 SW Configuration → Network에 나온다) `1_save_home.py real`이 「로봇 연결 실패」로 멈춘다. 그때는 `robot_template.json`의 `ip`를 우리 조 로봇 IP로 고치고 다시 실행한다. 그리퍼 길이 237 mm는 그리퍼 모델 JEGK-4276의 몸체 177 mm에 손가락 고정구 최대 길이 60 mm를 더한 값이다 [확인 필요: 실측]. 그리퍼는 D8에서 달지만 그 전에도 237을 그대로 둔다. 손목 카메라가 플랜지 아래로 나와 있어 0으로 바꾸면 최저 높이까지 내려갈 때 카메라가 작업대나 물체에 닿을 수 있다. 그리퍼를 단 뒤 플랜지 면에서 다 닫은 손가락 끝까지 잰 값이 다르면 `robot.json`의 `tool_offset_mm`을 고치고 `python 1_save_home.py real`을 다시 실행한다.

2. 연습 파일 3개를 만든다. 실습실 값 파일(practice가 false)이 이미 있으면 덮어쓰지 않는다.

```bash
cd code/D6
python 0_make_sample.py
```

3. 조에서 카메라를 연결한 노트북 한 대로 실습실 카메라의 내부 파라미터를 저장하고, intrinsics.json을 조원에게 나눈다. 연습만 하는 노트북은 이 단계를 건너뛴다(연습 intrinsics.json은 2번에서 만들었다).

```bash
python 1_save_intrinsics.py
```

> 참고: `1_save_intrinsics.py`는 depth map의 내부 파라미터를 읽는다. target.json의 u, v와 Z가 depth map 기준이고, 컬러 영상과 depth map의 픽셀 위치가 맞는다고 보고 계산한다. 물체가 사진에서 보이는 위치와 계산한 X, Y 부호가 일관되게 어긋나면 강사에게 알린다.

4. 홈 포즈를 저장하고 T_base_cam.json을 만든다. 실습실은 강사가 로봇을 홈 포즈에 세워 둔 상태에서 조에서 노트북 한 대가 `real`로 실행하고, T_base_cam.json과 robot.json을 조원에게 나눈다. 인자 없는 줄은 연습 로봇이 서 있는 자세를 저장하는 연습이다. 실습실 robot.json이 이미 있으면 덮어쓰지 않고 화면에 읽은 값만 보여 준다. 연습 실행은 T_base_cam.json을 만들지도 바꾸지도 않는다.

```bash
python 1_save_home.py
python 1_save_home.py real
```

> 참고: 두 번째 줄(`real`)은 실습실에서만 실행한다. robot.json이 없거나 연습 파일이면 `robot_template.json`으로 실습실 robot.json을 만든다. 최저 높이와 작업 범위는 `intrinsics.json`(3번)과 빈 작업대 depth(`code/D5/captures/floor_depth.tiff`)로 계산한다. 그래서 `real`을 실행하기 전에 로봇이 홈 포즈에 서 있을 때 작업대의 물체를 치우고, `code/D5`에서 `captures/floor_depth.tiff`를 지운 뒤 `python 1_capture_scene.py`로 빈 작업대를 다시 찍어 둔다. 다른 자세에서 찍은 빈 작업대 depth를 쓰면 최저 높이가 틀리는데 코드는 이 차이를 잡지 못한다. 「작업대 면 Z … → 최저 높이 …」 줄 대신 「작업 범위를 정하지 못했습니다」가 나오면 그 줄의 안내대로 준비한 뒤 다시 실행한다. 이 값이 비어 있는 동안에는 실습 3에서 로봇이 움직이지 않는다. 끝단이 수직에서 2° 넘게 기울어 있으면 「끝단이 수직에서 … 기울어 있습니다」로 멈추니 강사가 펜던트로 맞춘다. 펜던트의 TCP 설정은 0이어야 한다. 출력의 「카메라 위치(베이스)」 줄이 실제 카메라 자리와 맞는지 눈으로 본다.

5. 2_to_base.py의 `pixel_to_camera()`에서 빈칸 1을 채운다.

```python
x = (u - k["cx"]) * z / k["fx"]
# TODO(빈칸 1): 위 줄과 같은 방식으로 세로 방향 Y를 쓴다 (v, k["cy"], k["fy"]).
y = ____
```

6. 실행한다. 카메라 좌표 줄이 나온 뒤 NameError가 나면 빈칸 2 때문이다. 실습 2에서 채운다.

```bash
python 2_to_base.py
```

카메라와 로봇 없이 연습 파일로 하면 `python 2_to_base.py sample`로 실행한다. D5의 연습 target.json(`../D5/captures/sample/target.json`)을 읽고, 결과는 항상 연습 파일(practice true)로 만든다.

7. 우리 target.json 값과 intrinsics.json 값으로 X, Y를 손으로 계산하고 출력과 비교한다.

### 실행 결과

`0_make_sample.py`의 출력:

```text
연습 파일 저장: intrinsics.json
연습 파일 저장: T_base_cam.json
연습 파일 저장: robot.json
```

`1_save_home.py`의 출력(연습):

```text
지금 끝단: X 450.0  Y 60.0  Z 285.0 mm  자세 (180.0, 0.0, 0.0)°
지금 관절: (0.0, -90.0, 90.0, -90.0, -90.0, 0.0)°
저장: robot.json (home_joints_deg, home_tool_pose)
```

연습 파일로 실행한 `2_to_base.py sample` 출력 예시:

```text
목표 물체: 상자  u 827.1  v 654.9  Z 332.7 mm  사진 각도 -9.5°
연습 파일로 계산합니다(intrinsics.json, T_base_cam.json, D5 연습 장면 target.json). 실습실 로봇에는 쓰지 않습니다.
한 점 (D5 중심과 Z 중앙값) 카메라 좌표 (mm): X    34.4  Y      …  Z   332.7
```

`…` 자리는 빈칸 1을 채우고 실행하면 나오는 Y 값이다. 손계산과 비교한다.

### 손계산 확인

식에 넣는 값은 `../D5/target.json`의 u, v, Z와 `intrinsics.json`의 fx, fy, cx, cy다. X와 Y를 손으로 계산해 출력과 비교한다. 출력한 카메라 좌표는 `base_target.json`의 `camera_mm`에 저장된다.

> 참고: 연습 예: X = (827.1 − 640) × 332.7 / 1811.6 = 34.4 mm. 손계산과 출력이 0.1 mm 안에서 같으면 맞다.

> 참고: 이 README의 연습 숫자(34.4, 423.8, 22.3 등)는 D5 README의 target.json 예시(D5 연습 장면 0번 target.json의 u 827.1, v 654.9, Z 332.7 mm)에서 나온 값이다. 연습 장면에는 점수가 비슷한 상자가 둘 있어서 어느 쪽이 목표가 될지는 model.pt마다 다르므로, 내 출력이 이 숫자와 달라도 오류가 아니다. 숫자를 맞춰 보려면 D5 README의 target.json 예시를 `../D5/captures/sample/target.json`으로 저장하고 `python 2_to_base.py sample`을 실행한다. 이때는 mask가 없어서 「연습: target.json에 mask가 없어 … 높이 … 마스크를 씁니다」 줄이 한 줄 더 나오고, 점 전체 숫자는 아래 예시와 같다.
> 참고: 위 숫자는 intrinsics.json, T_base_cam.json이 연습 파일(practice true)일 때의 값이다. 실습 1에서 실습실 값(practice false)을 저장한 뒤에는 `python 2_to_base.py sample`도 우리 조 intrinsics.json, T_base_cam.json으로 계산하므로 `X 34.3 Y 26.3`, 베이스 X, Y, 각도처럼 이 README의 숫자와 몇 mm 또는 몇 도 다르게 나올 수 있다. 오류가 아니다. 숫자를 그대로 맞춰 보려면 `intrinsics.json`, `T_base_cam.json`, `robot.json`을 다른 이름으로 옮겨 두고 `python 0_make_sample.py`, `python 1_save_home.py`로 연습 파일을 만들어 돌린 뒤 옮겨 둔 파일을 되돌린다. 같은 이유로 아래 실습 3 순서 5와 「거부 확인 표」 숫자(막지 못한 고장이 몇 개인지 포함)도 우리 조 값에서는 조금 다를 수 있다. 이때는 우리 조 출력을 기준으로 푼다.

> 참고: RealSense 예제 [3_click_to_3d.py](https://github.com/portal301/ur-python-tutorial/blob/main/Session2_openCV_and_3D_camera/2_3d_data/3_click_to_3d.py)는 이 계산을 `rs.rs2_deproject_pixel_to_point(intrin, [x, y], depth)` 한 줄로 한다. 함수 안에서는 X = (u − cx)·Z / fx와 같은 방식으로 계산한다(Y는 세로 방향이라 v, cy, fy를 쓴다). 단위는 m이다(우리 코드는 mm).
>
> 라이브러리 함수가 없는 카메라도 fx, fy, cx, cy만 있으면 이 두 줄로 계산할 수 있다. 그래서 오늘은 이 두 줄을 직접 쓴다.

### 실물 측정: 우리 조 물체의 X, Y 부호

로봇은 필요 없다. 우리 조 `../D5/target.json`의 u, v와 `intrinsics.json`의 cx, cy로 푼다.

1. u, v, cx, cy를 읽는다.
2. `2_to_base.py`를 실행하기 전에 u와 cx, v와 cy를 견줘 X와 Y의 부호를 먼저 말해 본다. u가 cx보다 작으면 X는 음수이고, v가 cy보다 작으면 Y는 음수다.
3. 실행해 출력 부호와 맞는지 본다. 다르면 u, v, cx, cy 중 잘못 읽은 값을 찾는다. 출력 부호는 `base_target.json`의 `camera_mm`에 저장된다.

> 참고: 실습실 intrinsics.json이 아직 없으면 연습 파일 값으로 풀고, 강사에게 「연습 파일 값」이라고 말한다.

> 교훈: 물체가 사진 중심(cx, cy)의 어느 쪽에 있는지가 카메라 좌표 X, Y의 부호를 정한다. 먼저 말한 부호와 출력이 다르면 u, v, cx, cy 중 잘못 읽은 값이 있다는 뜻이고, 이 X, Y가 실습 2에서 베이스 좌표로 바뀌는 입력이다.

### 실물 측정 2: 검출 오차를 mm로

로봇은 필요 없다. 오늘부터 오차는 px가 아니라 mm로 이어서 본다. D2, D5가 남긴 `captures/mm_error.json`(없으면 「없음」이다)과 우리 조 값으로 푼다.

1. `../D5/captures/mm_error.json`을 열어 `mean_abs_mm`(D5 물체 위치 오차 평균, mm)와 `practice`를 읽는다. `../D2/captures/mm_error.json`이 있으면 D2 값도 읽는다.
2. 우리 조 `../D5/target.json`의 `z_mm`와 `intrinsics.json`의 fx로 1 px가 몇 mm인지 구한다(t14와 같은 식: Z / fx).
3. D5 `mean_abs_mm`가 몇 px에 해당하는지 계산한다(mm ÷ 1 px의 mm).
4. 「D5 평균 오차 a mm는 약 b px이고, 검출 중심이 1 px 틀리면 로봇 목표는 c mm 틀린다.」의 a, b, c를 우리 값으로 채워 말해 본다.

강사가 조를 돌며 a, b, c를 묻는다. 이 값은 실습 5의 오차 사슬을 읽을 때 다시 쓴다.

> 교훈: 오차는 단계마다 mm로 쌓인다. Z가 클수록(카메라에서 멀수록) 같은 1 px가 더 큰 mm다. D5의 오차는 이 단계에서 줄지 않고 그대로 로봇 목표로 넘어간다.

### 도전 (5분)

`t01_pixel_x.py`의 fx를 1811.6에서 3623.2로 바꿔 실행한다. 마지막 줄(u 827.1)의 X가 34.4에서 17.2로 반이 되면 맞다(X = (u − cx) · Z / fx에서 fx가 두 배다). 확인한 뒤 fx를 원래 값으로 되돌린다. `2_to_base.py`가 읽는 intrinsics.json은 건드리지 않는다.

## 실습 2. 빈칸 2 채우고 검산하기 (11:00–11:45)

목표: 카메라 좌표에 4×4 행렬 T_base_cam을 곱해 로봇 베이스 좌표를 구하고, 물체를 옮겨 방향이 맞는지 확인한다.

시간: 필수 49분 / 전체 76분 (더 해 보기 22분, 도전 5분 포함)

| 순서 | 파일 | 난이도 | 빈칸 | 진행 체크포인트 | 분 |
|---|---|---|---|---|---|
| 1 | `t04_move_delta.py` | 2 | 옮긴 뒤 − 옮기기 전 | `방향이 맞음: ΔX +49.9  ΔY +0.2`, `X 방향이 반대: ΔX -49.9`, `X와 Y가 바뀜: ΔX +0.2  ΔY +50.0` 세 줄이 나온다 | 4 |
| 2 | `t05_matmul.py` | 3 | 4×4 행렬 곱하고 앞 3개 남기기 | `1을 붙임: [423.8 -34.4  22.3]`, `0을 붙임: [ -26.2  -34.4 -332.7]` 두 줄이 나온다 | 4 |
| 3 | `t02_cam_position.py` | 3 | T_base_cam @ origin | 첫 줄이 `카메라 위치 (베이스 X, Y, Z): [450.   0. 355.]`로 시작하고 T_base_cam의 넷째 열과 같다. 둘째 줄은 `작업대에서 카메라까지 높이: 362.7 mm`, 셋째 줄은 `수직에서 0.0° 기울어짐`으로 끝난다 | 4 |
| 4 | `t06_rotation_check.py` | 3 | r @ r.T | `정상` 줄은 True·행렬식 1.0, `숫자를 잘못 옮김` 줄은 False, `좌표 방향이 뒤집힘` 줄은 True·행렬식 -1.0이다 | 3 |
| 5 | `t07_unit_mm.py` | 3 | 이동 성분의 가장 큰 값이 10보다 작은지 | `mm로 적음: 통과`, `m로 적음: 멈춤`, `전부 0: 멈춤` 세 줄이 나온다 | 4 |
| 6 | `t15_tilt_lever.py` | 3 | Z · tan(각도) | `R이 1.0° 틀리면 물체 윗면 Z 332.7 mm에서 5.8 mm`, `R이 1.0° 틀리면 바닥 Z 358.0 mm에서 6.2 mm` 줄이 나온다 | 3 |
| 7 | `2_to_base.py` 빈칸 2 | 5 | t05와 같은 줄 | 「연습 파일로 계산합니다」 줄이 나오지 않는다. 「한 점 … 베이스 좌표 (mm): X … Y … Z …」 줄의 X, Y가 로봇 베이스에서 물체를 본 방향과 맞고(+X, +Y 화살표 기준), 마지막 줄이 `저장: base_target.json`이다. `base_target.json`의 `practice`가 false다 | 8 |
| 8 | 실물 측정 | — | 아래 「실물 측정: +X, +Y 50 mm 검산」 | `base_log.csv`에 세 줄(옮기기 전, +X 50 mm, +Y 50 mm)이 있고 ΔX +50, ΔY +50 쪽 줄이 맞는 방향이다 | 10 |
| 9 | `4_fault_inject.py` | 4 | 더 해 보기: fx 10% 크게, X·Y 거리 | 표 8줄이 나온다. 「멈춤」 3줄, 「파일 검사는 통과」 5줄이다. 통과한 줄의 mm 값은 우리 조 `T_base_cam.json`의 카메라 높이로 계산해 조마다 다르고, 작업 범위 밖인 자리는 「거부」로 나온다. mm 값이 하나라도 있으면 마지막 줄이 `검사를 통과한 고장의 어긋남은 최대 … mm다`로 시작한다 | 6 |
| 10 | 실물 측정 2 | — | 더 해 보기: 아래 「실물 측정 2: 고장 표 읽기」 | 출력 표에서 「5곳이 같은 고장」 이름과 「가운데만 0인 고장」 이름을 짚을 수 있다 | 10 |
| 11 | 실물 측정 3 | — | 더 해 보기: 아래 「실물 측정 3: 우리 고장 하나 추가」 | 추가한 고장의 출력 줄이 나왔고, 5곳이 같은지 다른지 출력에서 읽었다 | 6 |
| 12 | 실물 측정 4 | — | 아래 「실물 측정 4: 카메라가 베이스에서 어디에 있나」 | 조 파일에서 읽은 카메라 위치(베이스 X, Y, Z mm)를 말할 수 있고, 줄자로 어림한 값과 방향이 같다 | 6 |
| 13 | 체크포인트 확인 | — | `python submit.py`를 실행한다. 강사가 조를 돌며 위 화면을 본다 | `python submit.py`의 「실습 2」 항목이 모두 「통과」다. 위 1\~8, 12의 체크포인트(더 해 보기 9\~11번 제외)가 화면에 있다 | 3 |

> 참고: 순서 1\~6의 숫자는 빈칸 연습 파일 안에 적힌 값으로 계산한 것이라 실습실에서도 그대로 나온다. 순서 7부터는 우리 조 파일(`intrinsics.json`, `T_base_cam.json`, D5에서 찍은 `target.json`)로 계산하므로 조마다 숫자가 다르다. 「연습 파일로 계산합니다」 줄이 나오면 연습 파일이 섞인 것이니 실습 1 순서 3, 4를 다시 한다.

용어: 회전 행렬 r이면 `r @ r.T`(r과 r을 뒤집은 행렬의 곱)가 단위행렬(대각선만 1인 행렬)이고 행렬식(행렬에서 나오는 숫자 하나)이 1이다. 행렬식이 −1이면 좌표 방향이 거울처럼 뒤집힌 것이다.

예제 코드: `2_to_base.py`, `4_fault_inject.py` (D5의 `1_capture_scene.py`, `2_pick_target.py`를 검산에 다시 쓴다)

### 주요 함수와 역할

- `load_extrinsic()` (2_to_base.py): T_base_cam.json에서 4×4 행렬을 읽고 마지막 줄이 [0, 0, 0, 1]인지, 왼쪽 위 3×3(방향 R)이 회전 행렬(축 방향만 돌리고 길이는 바꾸지 않는 행렬)인지, 이동 성분 단위가 mm인지 검사한다. T_base_cam은 카메라와 로봇 베이스 사이의 위치 관계(extrinsic)를 4×4 행렬로 쓴 것이고, 실습 1의 `1_save_home.py real`이 만들었다. 파일의 모양이 다르면 이 함수만 고친다.
- `camera_to_base()` (2_to_base.py, 빈칸 2): 카메라 좌표 (X, Y, Z)를 로봇 베이스 좌표로 바꾼다. 행렬에 곱하려고 끝에 1을 붙인 값에 `t_base_cam`을 곱한 뒤 앞 3개만 남기는 줄을 채운다.
- `main()` (2_to_base.py): 두 변환 결과를 출력하고 base_target.json에 저장한다. target.json이 없으면 지난 base_target.json을 지우고 멈춘다.
- `t15_tilt_lever.py`: 카메라 방향 R이 각도 θ만큼 틀리면 거리 Z에서 `Z · tan θ` mm 옆으로 어긋난다. 빈칸은 이 한 줄이다.
- `FAULTS`, `shift_mm()` (4_fault_inject.py, 빈칸 2곳): 틀린 값 8가지를 임시 폴더에 쓰고, 실제 코드(`load_intrinsics`, `load_extrinsic`, `check_pose`)에 통과시킨다. 멈추면 멈춘 곳을, 통과하면 맞는 값과 베이스 X, Y가 몇 mm 다른지 사진 속 자리 5곳(가운데, 네 모서리 쪽)에서 보여 준다. 조 파일은 고치지 않는다. `rot_x`는 카메라 X축 둘레, `rot_z`는 카메라가 보는 Z축 둘레로 방향 R을 돌린다.

### 순서

1. T_base_cam.json을 확인한다. 실습 1의 `1_save_home.py real`이 만든 파일이고 아래 형식(단위 mm)이다. 연습이면 `python 0_make_sample.py`가 만든다. 연습 파일에는 `setup` 줄이 없고 `practice`가 true다.

```json
{
  "practice": false,
  "setup": "eye_in_hand",
  "T_base_cam": [
    [r, r, r, tx],
    [r, r, r, ty],
    [r, r, r, tz],
    [0, 0, 0, 1]
  ]
}
```

> 참고: 이동 성분은 mm이고, 행렬은 카메라 좌표를 베이스 좌표로 바꾸는 방향(T_base_cam)이다. 손으로 옮겨 적은 값이 반대 방향(베이스 → 카메라)이거나 단위가 m이면 `load_extrinsic()`이 멈추거나 좌표가 틀리게 나오니, 손으로 고치지 말고 `python 1_save_home.py real`을 다시 실행한다(고정 카메라면 카메라 보정을 다시 해 저장한다).

2. 2_to_base.py의 `camera_to_base()`에서 빈칸 2를 채운다.

```python
p = np.concatenate([p_cam, np.ones_like(p_cam[:1])])  # (X, Y, Z, 1). 점 N개면 맨 아래에 1을 N개 붙여 4×N이 된다
# TODO(빈칸 2): t05와 같은 줄이다(변수 이름만 T에서 t_base_cam으로 다르다). 4×4 행렬 t_base_cam과 p를 곱한 결과(@)에서 앞 3개만 남긴다.
p_base = ____
```

3. 실행한다.

```bash
python 2_to_base.py
```

4. 위 3번의 실행 결과를 확인한다. 실습실 intrinsics.json, T_base_cam.json으로 계산한 우리 값은 `base_target.json`에 저장되고, `captures/base_log.csv`에 한 줄 덧붙는다. 같은 명령을 한 번 더 실행하지 않는다. 한 번 더 하면 같은 줄이 두 개 쌓여 5번 검산의 마지막 세 줄이 어긋난다.

5. 검산: 물체를 작업대의 베이스 +X 화살표 방향으로 50 mm 옮기고 D5부터 다시 실행한다. 이어서 +Y로도 50 mm 옮겨 본다. 옮기기 전 값은 순서 4의 실행이 남긴 줄이고, 옮길 때마다 `2_to_base.py`를 실행해 모두 세 줄(옮기기 전, +X 50 mm, +Y 50 mm)이 쌓이게 한다.

```bash
cd ../D5
python 1_capture_scene.py
python 2_pick_target.py
cd ../D6
python 2_to_base.py
```

> 참고: +X로 옮겼는데 X가 줄면 축 방향이 반대다. Y가 바뀌면 X와 Y가 바뀌었다. 같은 물체 윗면 Z가 자리마다 크게 다르면 카메라 기울기(회전)나 작업대 기울기를 의심하고 강사에게 알린다. 실습실에서 D2가 잰 작업대 바닥 depth는 342.2\~374.0 mm로 31.8 mm 달랐으므로, Z가 몇 mm 다른 것만으로는 오류가 아니다.

> 참고: 작업대에 베이스 +X, +Y 방향 표시가 없으면 강사에게 어느 쪽인지 묻고 표시를 붙인다.

6. (더 해 보기) 고장을 넣어 본다. 빈칸 2곳(fx를 10% 크게 넣는 줄, X, Y 거리 줄)을 채우고 실행한다. 로봇과 카메라는 쓰지 않는다.

```bash
python 4_fault_inject.py
```

> 참고: 틀린 값은 임시 폴더에만 쓴다. 조 파일(intrinsics.json, T_base_cam.json)은 바뀌지 않는다. 멈추는 줄은 실제 `2_to_base.py`가 쓰는 검사가 낸 메시지다. 사진 속 자리 5곳은 우리 조 `intrinsics.json`의 cx, cy와 `T_base_cam.json`의 카메라 높이에서 만든다.

> 참고: 연습 파일이 실습실 카메라 크기(Z 332.7 mm, fx 1811.6 px)라서 실습실에서도 비슷한 크기로 나온다 [추정: 같은 식으로 계산]. 이동 성분 X 5 mm는 5.0 mm 그대로이고, 방향 1°는 Z에 비례해 5.8 mm(Z 332.7)\~6.2 mm(Z 358)다(t15).

### 실행 결과

연습 파일로 실행한 출력 예시:

```text
한 점 (D5 중심과 Z 중앙값) 카메라 좌표 (mm): X    34.4  Y    26.2  Z   332.7
한 점 (D5 중심과 Z 중앙값) 베이스 좌표 (mm): X      …  Y   -34.4  Z    22.3
점 전체 31178개 베이스 좌표 (mm): 가운데 X      …  Y   -34.7  가장 높은 곳 Z    24.1
작업대 Z -7.7 mm  물체 높이 31.8 mm  (한 점과의 차이: ΔX -0.2  ΔY -0.3  ΔZ +1.8 mm)
베이스 각도(가장 길게 퍼진 방향, 베이스 X축에서): -81.1° (−90 초과 90 이하, 퍼짐 비 1.54)
저장: base_target.json
```

`…` 자리는 빈칸 2를 채우고 실행하면 나오는 X 값이다. 손계산(카메라 Y 26.2 → 베이스 X = −26.2 + 450 = 423.8)과 한 점 줄을 비교한다. 점 개수와 점 전체 값은 마스크에 따라 조금 다르다(위 숫자는 높이로 그린 마스크 기준).

> 참고: 한 점은 D5의 중심 (u, v)와 Z 중앙값으로 바꾼 예전 방식이다. 윗면이 평평하지 않은 물체(둥근 물체, 기울어 놓인 물체)는 중앙값이 「윗면」이 아니고, 카메라가 기울면 사진 속 중심이 물체 가운데와 어긋난다. 그래서 마스크 안 점을 모두 베이스 좌표로 바꾼 뒤, 베이스에서 X, Y 중앙값을 가운데로, Z가 가장 높은 쪽(95% 백분위)을 가장 높은 곳으로 쓴다. 베이스 Z는 곧 높이라 카메라가 기울어도 바로 고를 수 있다. 윗면이 평평한 연습 상자는 한 점과 X, Y 0.3 mm 안, Z 1.8 mm 차이다.

base_target.json 예시 (빈칸 2 자리는 `…`):

```json
{
  "name": "상자",
  "x_mm": "…",
  "y_mm": -34.7,
  "z_mm": 24.1,
  "table_z_mm": -7.7,
  "height_mm": 31.8,
  "yaw_base_deg": -81.1,
  "spread_ratio": 1.54,
  "points": 31178,
  "image_angle_deg": -9.5,
  "one_point_mm": ["…", -34.4, 22.3],
  "camera_mm": [34.4, "…", 332.7],
  "practice": true
}
```

> 참고: `image_angle_deg`는 사진 속 긴 변 각도(D5 값 그대로, u축에서 v쪽으로 잰다)이고 `yaw_base_deg`는 마스크 점들이 베이스 XY에서 가장 길게 퍼진 방향을 베이스 X축에서 잰 각도(°)다. 사진의 축과 베이스의 축이 다르므로 두 값은 같지 않다. 길쭉한 물체는 180° 돌려도 같으므로 −90 초과 90 이하로 접는다. 퍼짐 비(`spread_ratio`)가 1.2보다 작으면 둥근 물체로 보고 `null`이다(손목을 돌리지 않는다). D7이 이 값으로 그리퍼 각도를 출력한다.

> 참고: 연습 T_base_cam은 카메라가 작업대 위 355 mm에서 아래를 보는 배치다. 그래서 베이스 X = −카메라 Y + 450, 베이스 Y = −카메라 X, 베이스 Z = −카메라 Z + 355이다. 슬라이드 33에서 행마다 풀어 본다.

> 참고: z_mm는 물체의 가장 높은 곳의 베이스 Z다. D5 target.json의 z_mm(카메라에서 물체까지 거리의 중앙값)와 뜻이 다르다. `one_point_mm`은 비교용이고 D7·D8은 x_mm, y_mm, z_mm를 쓴다. practice가 true면 연습 파일로 계산한 것이라 실습실 로봇에 쓰지 않는다.

### 저장되는 파일

`2_to_base.py`를 실행할 때마다 `captures/base_log.csv`에 이름, 베이스 X, Y, Z, practice가 한 줄 덧붙는다. 검산은 마지막 세 줄의 차이(옮긴 뒤 − 옮기기 전)로 본다. `2_to_base.py`는 실행 끝에 practice가 False인 줄(실습실 값으로 계산한 줄)의 마지막 세 줄 차이를 ΔX, ΔY로 보여 준다. 연습 파일로 계산한 줄은 세지 않는다. 이 차이는 base_log.csv의 마지막 세 줄로 계산하므로, 검산을 끝낸 직후 출력으로 확인한다. 그 뒤 실습 4와 5에서 `2_to_base.py`를 또 실행하면 마지막 세 줄이 바뀌어 ΔX, ΔY도 달라진다. 반면 `submit.py`는 마지막 세 줄이 아니라 base_log.csv 어디에든 「옮기기 전 → +X 50 mm → +Y 50 mm」로 이어진 세 줄이 있는지 찾으므로, 뒤에 줄이 더 쌓여도 통과가 유지된다. +X로 옮긴 줄은 ΔX가 약 +50이고 ΔY가 거의 0이면 맞다. +Y로 옮긴 줄은 반대다.

> 참고: 카메라를 어디에 붙이느냐에 따라 좌표를 로봇에 넘기는 방법이 달라진다.
>
> - 우리 실습실: 카메라가 로봇 손목에 달려 있다(eye-in-hand). 카메라 위치는 로봇 자세에 따라 달라지므로 T_base_cam은 홈 포즈 한 자세에서만 맞는다. 그래서 사진을 홈 포즈에서 찍고, 이동이 끝나면 홈 포즈로 돌아온다. 홈 포즈를 바꾸면 T_base_cam을 다시 만든다. 카메라를 작업대 위에 고정하는 방식(eye-to-hand)이면 T_base_cam을 한 번 구해 두고 로봇 자세와 상관없이 쓴다. 고정 카메라를 설치한 뒤에는 그 방식으로 바꾼다.
> - 같은 저장소 Session4 예제 [move_to_obj_center.script](https://github.com/portal301/ur-python-tutorial/blob/main/Session4_AI_robot/4_pick_and_place/scripts/move_to_obj_center.script)도 카메라를 그리퍼에 붙였다(eye-in-hand). 노트북이 카메라 기준 좌표만 로봇에 보내고, 로봇이 `set_tcp(tcp_camera)`로 카메라 위치(손으로 잰 오프셋 `p[-0.03, -0.06, 0.03, 0, 0, 0]`, m)를 도구 끝으로 지정한 뒤 `pose_trans(get_actual_tcp_pose(), p_rel)`로 현재 자세 기준 목표를 만든다. 촬영한 순간의 로봇 자세를 기준으로 계산한다는 점은 우리와 같다. 다른 점은 우리는 홈 포즈에서 4×4 행렬 T_base_cam을 계산해 두고 쓴다는 것이다. 촬영 뒤 로봇을 움직이면 다시 찍어야 하고 손으로 잰 오프셋의 오차가 그대로 위치 오차가 된다.
> - 그 예제는 depth의 절반 높이(`buf[3]/2`)까지만 내려간다. 우리 `3_move_above.py`가 물체 위 띄우는 높이(CLEARANCE_MM)에서 멈추는 것과 같은 목적이다.

### 실물 측정: +X, +Y 50 mm 검산

로봇은 쓰지 않는다. 로봇이 멈춰 있고 움직이는 명령이 없는 것을 확인한 뒤에만 물체를 손으로 옮긴다.

1. 순서 5의 검산을 한다. 물체를 +X로 50 mm 옮겨 D5부터 다시 실행하고, 이어서 +Y로 50 mm 옮겨 다시 실행한다.
2. 결과는 `captures/base_log.csv`에 남는다. 옮기기 전과 옮긴 뒤의 차이는 `t04_move_delta.py`의 ΔX, ΔY와 같은 방식으로 뺀다. `2_to_base.py`가 실행 끝에 계산해 보여 준다.
3. 우리 조 결과가 t04 출력의 세 줄(방향이 맞음, X 방향이 반대, X와 Y가 바뀜) 중 어느 줄과 닮았는지 본다.

> 교훈: 물체를 +X, +Y로 50 mm 옮겼을 때 ΔX, ΔY가 (+50, 0), (0, +50) 모양으로 나와야 좌표 변환의 축 방향이 맞다는 뜻이다. X 방향이 반대이거나 X와 Y가 바뀌었으면 축·행렬 방향이 틀린 것이므로, 로봇을 움직이는 실습 3 전에 고친다.

### 실물 측정 2: 고장 표 읽기

더 해 보기다. 로봇은 필요 없다. 순서 6의 출력(8줄)으로 푼다. 우리 조 파일 값으로 나온 출력이어야 한다(연습 파일이면 연습 값이라고 강사에게 말한다).

1. 「멈춤」 줄 3개와 「파일 검사는 통과」 줄 5개를 나눈다. 통과한 고장 중에서 안전 검사가 「거부」한 줄도 있는지 본다.
2. 통과한 고장 중 5곳이 모두 같은 값인 고장(이동 성분 X 5 mm, 방향 1°)과, 가운데는 0.0인데 모서리 쪽이 큰 고장(fx 10%, 보는 축 둘레 3°)을 두 묶음으로 나눈다. 이동 성분 X와 fx의 모양 차이를 말로 설명해 본다.
3. 「방향 1° 틀림」 줄의 값을 t15의 식 `Z · tan 1°`로 구한 값과 비교한다. Z는 `T_base_cam.json`의 카메라 높이(셋째 행의 마지막 값)에서 25 mm를 뺀 값이다(Z 1 mm마다 0.0175 mm. 연습 파일은 Z 330 mm에서 5.8 mm). 0.5 mm 안에서 같으면 맞다.
4. 5곳이 같은 고장은 실습 4의 5회 오차에서 「모든 회가 같은 양」으로, 가운데만 0인 고장은 「카메라에서 멀수록 커지는 양」으로 보인다. 각각 실습 5 원인 표의 어느 줄인지 찾아 본다.

통과한 고장 중 가장 큰 값, 5곳이 같은 고장의 이름, 원인 표의 줄을 화면에서 짚으면 체크포인트를 통과한다.

> 참고: 실습실 robot.json의 작업 범위가 좁으면 모서리 쪽 5곳 중 일부가 통과한 고장에서도 「거부」로 나올 수 있다. 거부 칸은 비교에서 빼고 남은 칸으로 2번의 두 묶음을 나눈다. 표는 물체 윗면을 베이스 Z 25 mm로 두고 그 위 100 mm를 목표로 검사한다. 우리 작업 범위 Z가 125 mm를 포함하지 않으면 다섯 줄이 모두 「거부」로 나오니 강사에게 알린다. 「행렬 방향이 반대」 줄은 작업 범위가 넓으면 일부 자리가 통과해 큰 값이 나올 수 있다. 이 줄은 두 묶음에 넣지 않는다.

> 교훈: 코드 검사는 값이 비었거나 단위·모양이 틀린 것을 막는다. 숫자가 조금 틀린 것(5 mm, 1°, fx 10%)은 모든 검사를 통과해 틀린 좌표를 낸다. 이런 오차는 실습 4에서 자로 재야 보인다.

### 실물 측정 3: 우리 고장 하나 추가

더 해 보기다. 로봇은 필요 없다. `4_fault_inject.py`의 `FAULTS` 맨 아래에 줄 하나를 추가한다.

1. 고장 하나를 정한다. 예: `cy`를 20 px 옮김, `T_base_cam`의 높이 이동 성분(Z)을 10 mm 틀리게, 카메라 방향 0.5° 틀림. `with_cell`, `with_shift`, `rot_x`, `rot_z`로 만든다.
2. 실행해서 5곳의 어긋남이 같은지 다른지, 몇 mm인지 출력에서 읽는다.
3. 5곳이 같으면 「모든 회가 같은 양」, 가운데만 0이고 모서리 쪽이 크면 「멀수록 커짐」이다. 어느 쪽인지 원인 표의 줄과 맞춘다.
4. 확인한 뒤 추가한 줄을 지운다.

> 교훈: 어떤 값이 틀렸을 때 오차가 자리와 상관없이 같은 크기인지, 자리에 따라 달라지는지를 직접 만든 고장으로 보면 실습 4의 5회 오차에서 원인을 가리는 눈이 생긴다.

### 실물 측정 4: 카메라가 베이스에서 어디에 있나

로봇은 움직이지 않는다. 조 파일 `T_base_cam.json`을 열어 읽고, 줄자로 어림한 값과 비교한다. 로봇이 홈 포즈에 서 있을 때 잰다. 카메라에는 손을 대지 않는다.

1. `T_base_cam.json`의 4×4 행렬에서 첫째, 둘째, 셋째 행의 마지막 값을 읽는다. 카메라 렌즈가 있는 자리의 베이스 좌표 X, Y, Z다(연습 450, 0, 355). `t02_cam_position.py`의 첫 줄과 같은 값이다.
2. 로봇 베이스 가운데에서 카메라 렌즈 바로 아래 작업대 점까지를 줄자로 잰다. 베이스 +X 방향으로 몇 mm, +Y 방향으로 몇 mm인지 1번의 X, Y와 비교한다.
3. 작업대에서 렌즈까지 높이를 줄자로 잰다. 1번의 Z에서 `base_target.json`의 `table_z_mm`를 뺀 값과 비교한다(연습 355 − (−7.7) = 362.7 mm).
4. 셋째 행의 셋째 값을 읽는다. −1에 가까우면 카메라가 바로 아래를 본다. `t02_cam_position.py`의 `T_base_cam`을 우리 조 값으로 바꿔 실행하면 수직에서 몇 도 기울었는지 나온다.

파일 값, 줄자로 잰 값, 둘의 차이를 X, Y, 높이마다 적는다. 합격 기준 mm는 정하지 않았다. X, Y의 부호가 반대이거나 차이가 줄자로 어림한 탓이라고 보기 어려우면 강사에게 보정 파일 확인을 요청한다. 읽은 세 값과 줄자로 잰 값을 화면과 실물에서 짚으면 체크포인트를 통과한다. 연습만 하는 노트북은 2, 3번을 건너뛴다.

> 교훈: T_base_cam의 이동 성분은 카메라가 있는 자리다. 줄자를 대어 보는 것만으로도 방향이 뒤집힌 값과 단위가 틀린 값을 가려낼 수 있다. 홈 포즈를 바꾸면 이 값이 바뀌므로 `python 1_save_home.py real`을 다시 실행하고, 카메라를 손목에서 다시 달았으면 손-눈 보정부터 다시 한다.

### 도전 (5분)

`t07_unit_mm.py`의 「mm로 적음」 줄 값을 `[8.0, 0.0, 5.0]`으로 바꿔 실행한다. 값이 mm여도 가장 큰 값 8.0이 10보다 작아 「멈춤」이 나온다. 이유를 생각해 말해 보고, 확인한 뒤 원래 값으로 되돌린다.

## 실습 3. 연습 로봇으로 거부를 확인하고 첫 이동 (13:25–14:25)

목표: 연습 로봇으로 목표 높이와 작업 범위를 확인한 뒤, 강사와 함께 실습실 로봇을 물체 위에 멈춘다.

**발표자료 62–69쪽과 내 화면 비교.** `2_to_base.py`의 「한 점」과 「점 전체」를 찾는다. 「한 점」은 D5의 중심 픽셀 좌표에 마스크 안 depth 중앙값을 붙여 계산한 비교값이다. 그 픽셀 하나의 depth와 다를 수 있다.

1. `base_target.json`에서 `x_mm`, `y_mm`, `z_mm`를 찾는다. 마스크 안 유효점을 각각 베이스 좌표로 바꾼 뒤 X와 Y는 중앙값, Z는 95백분위로 정한다. `one_point_mm`은 이동에 쓰지 않는다.
2. 빈 작업대의 같은 영역에서도 베이스 Z를 구한다. 그 중앙값이 `table_z_mm`이다. `height_mm`은 `z_mm`에서 `table_z_mm`을 뺀 물체 높이다. 카메라가 기울면 카메라 방향의 depth 차이와 수직 높이는 다르다.
3. 첫 이동의 목표 Z는 `z_mm + CLEARANCE_MM`이다. 예를 들어 연습 장면에서 윗면 Z가 24.1 mm, 작업대 Z가 −7.7 mm면 물체 높이는 31.8 mm다. 윗면에서 100 mm 위는 Z 124.1 mm다. 131.8 mm가 아니다.

발표자료의 OCID 상자는 공개 사진으로 계산한 별도 예시다. 조별 파일에 좌표나 보정값을 옮겨 적지 않는다.

시간: 필수 47분 / 전체 65분 (더 해 보기 13분, 도전 5분 포함). 13:25–14:25 중 15분은 쉬는 시간이다.

| 순서 | 파일 | 난이도 | 빈칸 | 진행 체크포인트 | 분 |
|---|---|---|---|---|---|
| 1 | `t08_target_z.py` | 3 | 목표 자세 Pose 만들기 (Z = 물체 윗면 Z + CLEARANCE_MM) | `띄우는 높이 100 → 끝단 Z 122.3 mm, 작업 범위 안 (30~400)`과 「작업 범위 밖」 두 줄이 나온다 | 4 |
| 2 | `t09_workspace.py` | 3 | low <= value <= high | `범위 안 (122.3): 통과` 한 줄과 「거부」 세 줄(위로 벗어남, 아래로 벗어남, nan)이 나온다 | 4 |
| 3 | `t10_timeout.py` | 3 | 지금 시각이 deadline을 넘었는지 | `5 s 걸리는 이동: 도착 (5.0 s)`, `20 s 걸리는 이동: 제한 시간 초과 (15.0 s): 도착 대기 종료` 두 줄이 나온다 | 4 |
| 4 | `3_move_above.py` 연습 로봇 | — | 빈칸 없음. 값 3개를 바꿔 거부 확인 | 값 3개를 바꿀 때마다 아래 「거부 확인 표」 마지막 줄과 같은 `안전 검사: …` 줄이 나오고, 원래 값(100.0, 20.0)으로 되돌렸다 | 10 |
| 5 | 연습 장면: `4_fault_inject.py move sample` / 조 목표: `4_fault_inject.py move` | — | 더 해 보기: 둘 중 하나만 실행한다. 모두 연습 로봇만 쓴다 | 8가지 중 `연습 로봇: 직선 이동` 줄까지 간 것이 4개, 파일 검사 「멈춤」이 3개, 「안전 검사」 거부가 1개다(연습 파일) | 4 |
| 6 | 이동 전 확인 | — | 아래 「이동 전 확인: 물체 높이 대조」 | 자로 잰 물체 높이와 `2_to_base.py` 출력의 「물체 높이」 차이를 구했고 3 mm 안이다(연습만 하면 24.1 − (−7.7) = 31.8 mm 검산) | 4 |
| 7 | `3_move_above.py low` 연습 로봇 | — | 빈칸 없음. 띄우는 높이 50 mm | `목표: 상자 중심 위 50 mm  X 423.6  Y -34.7  Z 74.1 mm  (이동 종류 low)`가 나온다(연습 파일). 거부되면 마지막 줄의 한계가 실물 측정에서 구한 최소 CLEARANCE_MM과 같다 | 3 |
| 8 | `3_move_above.py real` 실습실 첫 이동 | — | 이동 전에 출력되는 목표 줄을 먼저 보고, 검사 통과 후, 비상정지 옆 사람 확인 후에만 실행 | `목표:` 줄의 Z에서 base_target.json의 z_mm를 뺀 값이 100.0이다. 끝단이 물체 위에 서면 휴대폰으로 사진을 찍어 `captures/first_move.jpg`로 넣고(`3_move_above.py`는 사진을 저장하지 않는다), Enter 뒤 홈 포즈로 돌아온다 | 8 |
| 9 | 실물 측정 | — | 아래 「실물 측정: CLEARANCE_MM 한계」 | 최대·최소 CLEARANCE_MM 계산값에 맞는 통과 값과 거부 값을 직접 실행해 확인했다 | 7 |
| 10 | 실물 측정 2 | — | 더 해 보기(5번을 한 조만): 아래 「실물 측정 2: 막지 못한 고장은 어디로 가나」 | 두 고장의 도착 위치와 물체 중심의 차이(mm, 방향)를 출력에서 읽어 말할 수 있다 | 5 |
| 11 | `t18_tool_flange.py` | 3 | 더 해 보기 (D8 미리 보기): 플랜지 = 손가락 끝 − 그리퍼 길이 × 도구 Z축 (`robot_io.to_flange`와 같은 계산) | `곧게 아래 (180, 0, 0), 그리퍼 237 mm → 플랜지 X 423.6  Y -34.7  Z 361.1 mm`와 `20° 기울임 (180, 20, 0), 그리퍼 237 mm → 플랜지 X 504.7  Y -34.7  Z 346.8 mm`가 나오고, 그리퍼 0 mm 두 줄은 Z 124.1(손가락 끝 그대로)이다 | 4 |
| 12 | 체크포인트 확인 | — | `python submit.py`를 실행한다. 강사가 조를 돌며 위 화면을 본다 | `python submit.py`의 「실습 3」 항목이 모두 「통과」다. 위 1\~4, 6\~9의 체크포인트(더 해 보기 5, 10, 11번 제외)가 화면, 파일에 있다 | 3 |

> 참고: 조마다 로봇이 한 대라 8번 차례가 오기 전에는 5\~7번과 9, 10번 실물 측정을 먼저 한다. 로봇 차례가 아닌 조원은 4번의 거부 확인을 연습 로봇으로 해 본다.

예제 코드: `3_move_above.py`, `4_fault_inject.py` (공용 파일: `robot_io.py`)

### 주요 함수와 역할

- `main()` (3_move_above.py): 연결한 뒤 `require_home()`으로 로봇이 홈 포즈인지 확인하고, base_target.json의 물체 중심 위로 띄우는 높이(CLEARANCE_MM, 100 mm)를 목표로 `move_to()`를 부른다. 도착하면 목표를 move_log.csv에 남기고, 자로 잰 뒤 Enter를 받으면 `move_home()`으로 홈 포즈에 돌아온다. 안전 검사에 걸리면 `안전 검사: …` 메시지를 내고 멈춘다. 내려가서 집지 않는다.
- `load_limits()` (robot_io.py): robot.json에서 최저 허용 높이, 작업 범위, 속도 상한, 제한 시간을 읽는다. 값이 하나라도 비었거나 숫자가 아니면 멈춘다.
- `check_pose()` (robot_io.py): 목표 Z가 최저 허용 높이 이상인지, 목표가 작업 범위 안인지, 속도가 0보다 크고 상한 이하인지 검사한다.
- `move_to()` (robot_io.py): 출발 전에 비상정지 상태와 `check_pose()` 결과를 확인한다. 이동 중에는 비상정지와 도착 여부를 확인한다. 제한 시간을 넘기면 정지를 요청하고 도착 대기를 끝낸다. **실습실 브리지는 이동 중에 이 명령을 읽지 못한다. 위험하면 제한 시간을 기다리지 말고 즉시 펜던트 비상정지를 누른다.**
- `4_fault_inject.py move`: 고장 8가지마다 우리 조 `target.json` 물체의 베이스 좌표를 다시 계산해 연습 로봇(`FakeRobot`)으로만 이동을 시도한다. 파일을 읽을 때 멈추면 로봇에 가지 않고, 통과하면 `robot_io.move_to`의 안전 검사가 막는지 본다. 실습실 로봇에는 연결하지 않는다.
- `connect()` (robot_io.py): 연습 로봇(`FakeRobot`)이나 실습실 로봇(`RealRobot`)에 연결한다. practice가 true인 robot.json으로는 실습실 로봇에 연결하지 않는다.
- `FakeRobot` (robot_io.py): 이동 명령을 화면에 출력만 하는 연습 로봇이다.
- `RealRobot` (robot_io.py): 실습실 HCR-3A 로봇이다. 실제 로봇 API를 부르는 곳은 이 클래스뿐이다. 비상정지·위치·관절 상태는 컨트롤러의 상태 포트에서 읽고, 이동 명령은 펜던트에서 실행 중인 브리지 스크립트(강사가 펜던트에 넣어 둔 스크립트)로 보낸다. 그래서 `python 3_move_above.py real`을 실행하면 「펜던트에서 브리지 스크립트를 실행하세요」가 나오고, 강사가 펜던트에서 그 스크립트를 실행해야 접속한다. 위치만 읽는 `1_save_home.py real`은 브리지 스크립트가 필요 없다.
- `at_home()`, `require_home()`, `move_home()` (robot_io.py): `at_home()`은 관절 6개가 robot.json의 홈 관절값과 0.5° 안인지 본다. `require_home()`은 홈이 아니면 홈으로 돌려놓고 「홈 포즈로 돌려놓았으니 D5 촬영부터 다시 하세요」로 멈춘다(홈이 아니었다면 그 사이 찍은 사진에 로봇 팔이 찍혔을 수 있어서). `move_home()`은 지금 X, Y에서 작업 범위 Z 최대까지 곧게 올린 뒤 홈 관절값으로 관절 이동한다(관절 이동은 작업 범위를 검사하지 않아서, 작업대 가까이에서 바로 가면 물체를 칠 수 있다). 직선 이동은 특이점에 걸릴 수 있어서 홈으로는 관절 이동으로 간다. 이미 홈이면 움직이지 않는다.

### 순서

1. 연습 로봇으로 실행한다. 로봇은 움직이지 않고 보낼 명령만 출력한다.

```bash
python 3_move_above.py
```

2. 3_move_above.py 맨 위 값을 하나씩 바꿔 실행하고, 거부되는지 본다. 확인하면 원래 값으로 되돌린다. 바꿀 값과 기대 출력은 아래 「거부 확인 표」에 있다.

원래 값: CLEARANCE_MM = 100.0, SPEED_MM_S = 20.0

> 참고: 3_move_above.py는 robot.json에 홈 포즈가 없으면 「robot.json에 홈 포즈가 없습니다」로 멈춘다. 실습 1의 `1_save_home.py`를 먼저 실행한다.

> 참고: 모드 인자는 소문자 `real` 하나만 쓴다. `Real`, `--real`처럼 다른 인자를 쓰면 연습 모드로 돌지 않고 「모드는 소문자 real만 쓴다」로 멈춘다. 연습은 인자 없이 실행한다.

> 참고: robot.json은 실습 1에서 `1_save_home.py real`이 만들었다. 코드는 실행한 폴더의 `robot.json`을 읽는다(`robot_io.py`의 `ROBOT_PATH`). ip, z_min_mm, workspace_mm, speed_max_mm_s, timeout_s, tool_rotation_deg 중 `null`인 칸이 있으면 실행하지 않는다. 그때는 실습 1 순서 4를 다시 한다. `tool_offset_mm`은 플랜지에서 공구 끝까지의 길이(mm)다. 실습실 값은 그리퍼 길이 237 mm이고(`robot_template.json`), `move_to()`가 이 값을 빼서 플랜지 자세를 로봇에 보낸다. 그래서 최저 높이와 작업 범위는 플랜지가 아니라 손가락 끝에 적용된다. 그리퍼는 D8에서 단다. 그 전에는 손가락 끝 자리가 비어 있어 플랜지가 목표보다 237 mm 위에 선다. 펜던트 TCP는 0으로 두고 그리퍼 길이는 이 값에만 넣는다. 그리퍼 DO·DI 번호와 전원 한도는 D8·D9에서 다룬다. `home_joints_deg`, `home_tool_pose`는 `1_save_home.py real`이 채운 값이다. robot.json을 지웠다면 로봇이 홈 포즈에 서 있을 때 `python 1_save_home.py real`을 다시 실행한다.

3. (더 해 보기) 고장 8가지를 연습 로봇으로 확인한다. **목표 파일에 맞춰 한 줄만 실행한다.** 실습실 로봇에는 연결하지 않는다.

| 목표 파일 | 실행 명령 |
|---|---|
| 연습 장면 `../D5/captures/sample/target.json` | `python 4_fault_inject.py move sample` |
| 우리 조 `../D5/target.json` | `python 4_fault_inject.py move` |

이어서 연습 로봇으로 낮은 높이에서의 이동을 확인한다.

```bash
python 3_move_above.py low
```

> 참고: `low`는 띄우는 높이 `LOW_CLEARANCE_MM`(50 mm)로 이동하는 연습이다. 실습 4에서 `real low`로 쓴다. 안전 검사에 걸리면 이 실습의 실물 측정에서 구한 최소 CLEARANCE_MM보다 낮기 때문이니, `3_move_above.py` 맨 위 `LOW_CLEARANCE_MM`을 그 최소값보다 크게(올림한 정수에 5를 더해) 바꾸고 강사에게 알린다.

4. 실습실 로봇 첫 이동. 아래를 모두 확인한 뒤 실행하고 Enter를 누른다.

- 강사가 옆에 있다
- 비상정지 버튼 옆에 한 사람이 서 있다
- 로봇이 홈 포즈에 있다(아니면 `3_move_above.py`가 홈으로 돌려놓고 멈춘다)
- 로봇 주변과 이동 경로에 사람과 물건이 없다
- base_target.json의 practice가 false다

```bash
python 3_move_above.py real
```

> 참고: 예상과 다르게 움직이면 바로 비상정지 버튼을 누른다. 끝단이 물체 위에 서면 휴대폰으로 사진을 찍어 파일 이름을 `first_move.jpg`로 바꿔 `captures/` 폴더에 넣는다(`3_move_above.py`는 사진을 저장하지 않는다). 같은 `trial` 이동이 실패해 다시 돌리면 `move_log.csv`에 줄이 하나 더 쌓인다. 5회 계산은 마지막 5줄만 쓴다. 도착하면 목표가 `captures/move_log.csv`에 한 줄 덧붙는다. 자로 잰 뒤 Enter를 누르면 `move_home`이 관절 이동으로 홈 포즈에 돌아온다. 실측 예: 관절이 최대 61° 움직이는 이동을 속도 5 °/s로 12.7 s에 마쳤고 도착 관절 오차는 0.01°였다.

> 참고: 첫 이동 전에 강사가 로봇이 홈 포즈에 서 있는지, 펜던트의 TCP 설정(로봇 컨트롤러에 끝단 위치를 알려 주는 값)이 0(플랜지)인지, CLEARANCE_MM 100 mm가 끝단에 맞는지 확인한다. 그리퍼를 달기 전에는 플랜지가 물체 윗면에서 CLEARANCE_MM + 237 mm 위에 서므로, 플랜지에서 물체까지가 그만큼 먼 것이 정상이다. 공구 길이는 펜던트가 아니라 `robot.json`의 `tool_offset_mm`에 둔다. 로봇은 조마다 1대다. 강사가 옆에서 지켜보는 조 순서는 수업 때 정한다.

> 참고: 실습실 robot.json 실측 예(강사 장비): z_min 38 mm, 작업 범위 X −280\~−80, Y 220\~320, Z 38\~220 mm, speed_max 20 mm/s, tool_rotation (180, 0, −60). 우리 장비 값은 `1_save_home.py real`이 계산해 robot.json에 적는다(실습 1 순서 4). 기본값 SPEED_MM_S 20.0은 실습실 상한 20 mm/s와 같아 그대로 통과한다. 우리 speed_max_mm_s가 20보다 작으면 「속도 20 mm/s가 … 상한 … 이하여야 합니다」로 거부되니 SPEED_MM_S를 그 상한 이하로 낮춘다.

> 참고: 실습실에서 물체 위 100 mm까지 가는 직선 이동은 홈 포즈에서 약 160 mm이고 속도가 20 mm/s라 약 8 s다 [추정: 카메라가 손목에 달려 있던 때의 홈 TCP (−120.5, 209.8, 275.0)에서 작업 범위 안의 물체 위까지 거리 ÷ 20 mm/s]. 연습 로봇은 이동이 바로 끝나므로 이동 시간은 실습실에서만 느낀다. 작업 범위는 X 200 mm × Y 100 mm 크기라 물체는 그 안에 놓는다.

### 실행 결과

1번 연습 로봇 출력 예시:

```text
목표: 상자 중심 위 100 mm  X 423.6  Y -34.7  Z 124.1 mm
연습 로봇으로 실행합니다. 실습실 로봇은 움직이지 않습니다.
연습 로봇: 직선 이동 X 423.6  Y -34.7  Z 124.1 mm  자세 (180, 0, 0)°  속도 20 mm/s
도착. 끝단 바로 아래와 물체 중심 표시 사이를 자로 잰다(실습 4).
연습: 자로 재는 단계입니다. Enter를 누른 것으로 보고 홈 포즈로 돌아갑니다.
연습 로봇: 직선 이동 X 423.6  Y -34.7  Z 400.0 mm  자세 (180, 0, 0)°  속도 100 mm/s
연습 로봇: 홈 포즈로 관절 이동 (0.0, -90.0, 90.0, -90.0, -90.0, 0.0)°  속도 5 °/s
홈 포즈로 돌아왔습니다.
```

> 참고: 위 숫자는 연습 파일 기준이다. 실습 1에서 실습실 파일을 받았다면 목표 좌표와 Z 숫자가 다르게 나온다.

### 거부 확인 표

연습 robot.json 기준 숫자다. 실습실 robot.json(예: 작업 범위 Z 38\~220 mm, 최저 허용 높이 38 mm, 속도 상한 20 mm/s)이면 같은 검사가 걸리지만 숫자가 다르다. 출력 마지막 줄의 한계 숫자가 우리 robot.json 값과 같은지 본다.

| 바꾼 값 | 걸리는 검사 | 출력 마지막 줄 |
|---|---|---|
| CLEARANCE_MM = 500.0 | 작업 범위 | 안전 검사: Z 524.1 mm가 작업 범위 30\~400 mm 밖입니다. |
| CLEARANCE_MM = -20.0 | 최저 허용 높이 | 안전 검사: Z 4.1 mm가 최저 허용 높이 30 mm보다 낮습니다. |
| SPEED_MM_S = 300.0 | 속도 상한 | 안전 검사: 속도 300 mm/s가 0보다 크고 상한 100 mm/s 이하여야 합니다. |

고장 3줄은 실습 3 표 순서 5의 출력에서 찾는다. 아래 예시는 연습 장면(`move sample`) 기준이다. 우리 조 목표(`move`)를 썼다면 숫자가 다를 수 있다.

| 고장 | 막은 곳 | 출력 한 줄 |
|---|---|---|
| T_base_cam 숫자 한 칸을 잘못 옮김 | 파일 검사(`load_extrinsic`) | 멈춤: T_base_cam 검사: T_base_cam의 방향 R(왼쪽 위 3×3)이 회전 행렬이 아닙니다. |
| T_base_cam 행렬 방향이 반대 | 안전 검사(작업 범위) | 안전 검사: X -26.2 mm가 작업 범위 250\~750 mm 밖입니다. |
| T_base_cam 방향 1° 틀림 | 막지 못함 | 연습 로봇: 직선 이동 X 429.6  Y -34.4  Z 121.9 mm … (맞는 값에서 X, Y 5.8 mm 벗어남) |

### 이동 전 확인: 물체 높이 대조

로봇은 움직이지 않는다. 실습실 첫 이동(표 순서 8) 전에 한다. 목표 Z는 `z_mm + CLEARANCE_MM`이라 `z_mm`가 틀리면 끝단이 그만큼 낮거나 높게 간다.

1. 우리 조 물체의 높이(작업대에서 물체의 가장 높은 곳까지)를 자로 잰다.
2. `2_to_base.py` 출력의 `작업대 Z … mm  물체 높이 … mm` 줄에서 물체 높이를 읽는다. `base_target.json`의 `height_mm`와 같은 값이다.
3. 두 값의 차이를 구한다. 3 mm 넘게 다르면 로봇을 움직이지 않고 원인을 찾는다. 빈 작업대 사진(D5 바닥 depth)을 물체를 치우고 찍었는지, 마스크가 물체만 덮는지(D5 `captures/target.png`)를 본다.
4. 연습만 하는 노트북은 자 대신 검산한다. 가장 높은 곳 Z 24.1에서 작업대 Z −7.7을 빼면 31.8 mm다.

> 교훈: 로봇을 처음 움직이기 전에 자로 잴 수 있는 값 하나(물체 높이)를 변환 결과와 맞춰 본다. X, Y 방향은 실습 2의 50 mm 검산이 확인했고, Z는 이 대조가 확인한다.

### 실물 측정: CLEARANCE_MM 한계

로봇은 움직이지 않는다. 연습 로봇(`python 3_move_above.py`, `real` 없이)으로만 확인한다.

1. 우리 조 `base_target.json`의 `z_mm`, `robot.json`의 `z_min_mm`와 `workspace_mm`의 Z 범위를 읽는다. robot.json이 아직 연습 파일이면 연습 값으로 푼다.
2. 실행하기 전에 계산한다.
   - 최대 CLEARANCE_MM = Z 상한 − `z_mm`
   - 최소 CLEARANCE_MM = (`z_min_mm`(최저 허용 높이)와 작업 범위 Z 하한 중 큰 값) − `z_mm`
3. `3_move_above.py` 맨 위 CLEARANCE_MM에 넣어 실행해 본다. 끝나면 CLEARANCE_MM을 100.0으로 되돌린다.
   - 최대값: 소수점 아래를 버린 값을 넣어 통과하는지 본다. 그 값에 1을 더하면 거부되는지 본다.
   - 최소값: 소수점 아래를 올린 값(5.9이면 6처럼 수직선에서 오른쪽 정수)을 넣어 통과하는지 본다. 그 값에서 1을 빼면 거부되는지 본다.

계산한 최대값과 최소값에서 통과하는 값과 거부되는 값이 나뉘는지 화면으로 본다.

> 참고: 연습 값(`z_mm` 24.1, Z 범위 30\~400 mm, 최저 허용 높이 30 mm)이면 최대는 375.9 mm, 최소는 5.9 mm다. 우리 조 값은 다르다.

> 교훈: CLEARANCE_MM은 아무 값이나 쓸 수 있는 것이 아니라, 물체의 가장 높은 곳 Z(`z_mm`)에 더한 목표 높이가 작업 범위 Z와 최저 허용 높이 안에 들어오는 값만 통과한다. 물체마다 `z_mm`가 다르므로 한계도 물체마다 달라진다.

### 실물 측정 2: 막지 못한 고장은 어디로 가나

더 해 보기다. 표의 5번을 한 조만 한다. 로봇은 움직이지 않는다. 순서 5의 출력과 같은 장면으로 만든 `base_target.json`을 쓴다.

1. 안전 검사가 막지 못한 고장 2개(「이동 성분 X가 5 mm 틀림」, 「방향 1° 틀림」)의 목표 X, Y를 출력에서 읽는다.
2. 맞는 `base_target.json`의 X, Y를 빼서 실습실에서 로봇이 도착할 곳이 물체 중심에서 +X, +Y 중 어느 쪽으로 몇 mm 벗어나는지 구한다.
3. 이 두 고장은 5곳 모두 같은 양이 더해지는 고장이라(실습 2 실물 측정 2), 실습 4의 5회 오차에서는 5회가 같은 방향·크기로 나온다. 실습 5 원인 표의 첫 줄이다.

연습 값이면 두 고장 모두 +X 쪽이고 각각 약 5.0 mm, 약 5.8 mm다. 구한 벗어남(mm와 방향)은 실습 5의 원인 고르기에서 다시 쓴다.

> 교훈: 안전 검사는 비상정지, 최저 높이, 작업 범위, 속도, 제한 시간 5가지를 본다. 물체 위에서 5 mm 벗어난 목표는 모두 범위 안이므로 막지 못한다. 그 오차는 자로 재서만 알 수 있다.

### 도전 (5분)

`3_move_above.py` 맨 위 SPEED_MM_S를 robot.json의 속도 상한과 같은 값으로 바꿔 통과하는지 본다. 상한보다 0.1 mm/s 큰 값에서 거부되는지도 본다. 연습 로봇으로만 하고, 확인한 뒤 20.0으로 되돌린다.

## 실습 4. 물체 자리를 바꿔 5회 오차 측정 (15:00–15:45)

목표: 끝단이 물체 중심에서 X, Y로 얼마나 벗어났는지, 높이는 얼마나 다른지 자로 5번 잰다. 같은 자리 반복과 낮춘 높이로 오차의 성격을 가른다.

시간: 필수 71분 / 전체 81분.

| 순서 | 파일 | 난이도 | 빈칸 | 진행 체크포인트 | 분 |
|---|---|---|---|---|---|
| 1 | `t11_top_points.py` | 3 | np.percentile(z, TOP_PCT) | 네 줄의 95%가 24.2, 24.2, 24.2, 27.6 mm다. 최댓값은 「튀는 점 1개」 줄에서 61.0, 가운데 한 점은 「가운데가 뚫린 물체」 줄에서 -7.7이다 | 4 |
| 2 | `t12_worst_trial.py` | 4 | 가장 큰 거리의 회 번호 | `가장 큰 회: 3번, 거리 12.6 mm`, `나머지 4회 중 최대: 4.1 mm`가 나온다 | 4 |
| 3 | `t17_radial.py` | 3 | np.hypot(x 차이, y 차이) | `0번: 카메라 아래에서 43.2 mm` … `4번: … 81.8 mm`가 나오고 마지막 줄이 `가장 먼 장면: 3번`이다 | 3 |
| 4 | 5회 측정 (회마다 5분) | — | 이동 전에 출력되는 목표 줄을 먼저 보고, 검사 통과 후, 비상정지 옆 사람 확인 후에만 `3_move_above.py real`. 회마다 ΔX, ΔY와 끝단 높이를 잰다 | `captures/move_log.csv`에 `trial` 줄이 5개 있고 `submit.py`의 ERROR_DX_MM, ERROR_DY_MM, HEIGHT_RULER_MM에 숫자가 5개씩 있다 | 25 |
| 5 | `6_error_map.py` | 4 | 카메라에서 100 mm 멀어질 때 거리가 커지는 양 | 회 5줄 표 뒤에 `카메라에서 100 mm 멀어질 때 거리 … mm` 줄과 「읽는 법」 줄이 나오고(5회 거리 차가 자 눈금 0.5 mm의 2배보다 작으면 둘, 아니면 셋) `captures/error_map.csv`가 저장된다 | 8 |
| 6 | `3_move_above.py real repeat` | — | 같은 자리 3번. 이동 전에 출력되는 목표 줄과 안전 확인은 5회 측정과 같다 | `submit.py`의 REPEAT_DX_MM, REPEAT_DY_MM에 숫자가 3개씩 있고 `6_error_map.py` 출력에 「같은 자리 3회 흔들림」 줄이 나온다 | 8 |
| 7 | `3_move_above.py real low` | — | 같은 자리 2번. 띄우는 높이 50 mm | `submit.py`의 LOW_DX_MM, LOW_DY_MM에 숫자가 2개씩 있고 `6_error_map.py` 출력에 「5회째 자리: 높이 100 mm에서 거리 … → 50 mm에서 평균 …」 줄이 나온다 | 6 |
| 8 | 실물 측정 | — | 아래 「실물 측정: 작업 범위 가장자리까지 남은 거리」 | 5회 중 가장자리까지 가장 가까운 회와 그 거리(mm)를 `6_error_map.py` 출력에서 찾았다 | 5 |
| 9 | 실물 측정 2 | — | 아래 「실물 측정 2: 오차 지도 읽고 원인 가르기」 | 원인 표의 줄 하나와 그 근거 숫자를 `6_error_map.py` 출력에서 짚을 수 있다 | 5 |
| 10 | 체크포인트 확인 | — | `python submit.py`를 실행한다. 강사가 조를 돌며 위 화면을 본다 | `python submit.py`의 「실습 4」 항목이 모두 「통과」다. 위 1\~9의 체크포인트가 화면, 파일에 있다 | 3 |

> 참고: 4번에서 로봇이 움직이는 동안 나머지 조원은 지난 회의 ΔX, ΔY로 거리를 손으로 계산해 보고, 3번 `t17_radial.py`와 연습값 `python 6_error_map.py sample`을 먼저 한다. 거리는 √(ΔX² + ΔY²)이고 `6_error_map.py`가 5회 거리를 계산해 보여 준다. 회마다 `2_to_base.py` 출력의 「한 점과의 차이」 ΔZ도 읽는다. 0에 가까우면 윗면이 평평하고, 크면 윗면이 기울었거나 고르지 않다(연습 +1.8 mm, `t11_top_points.py`).

예제 코드: `3_move_above.py`, `2_to_base.py`, `6_error_map.py` (D5의 `1_capture_scene.py`, `2_pick_target.py`를 다시 쓴다. 연습: D5 `0_make_sample.py`, `2_pick_target.py sample` 다음 `2_to_base.py sample`)

### 주요 함수와 역할

- `main()` (D5 1_capture_scene.py): 물체 자리를 바꾼 장면을 새로 찍는다.
- `main()` (D5 2_pick_target.py): 새 장면에서 목표 물체를 찾아 target.json을 만든다.
- `main()` (2_to_base.py): 새 target.json을 베이스 좌표로 바꿔 base_target.json을 만든다.
- `main()` (3_move_above.py): 새 base_target.json의 물체 위 띄우는 높이로 끝단을 보낸다. `real` 뒤에 `repeat`(같은 자리 다시), `low`(높이 50 mm), `offset`(실습 5의 보정값 적용)을 붙이면 이동 종류가 바뀌고, 종류가 `captures/move_log.csv`의 `kind` 열에 남는다. 안 붙이면 5회 측정(`trial`)이다.
- `t17_radial.py`: 카메라 바로 아래(T_base_cam의 이동 성분 X, Y)에서 물체까지 수평 거리 `np.hypot(x − cam_x, y − cam_y)`를 구한다. 빈칸은 이 한 줄이다.
- `slope_per_100mm()` (6_error_map.py, 빈칸 1곳): 거리를 카메라 아래에서의 거리 r에 직선으로 맞춰 r이 100 mm 늘 때 거리가 얼마나 커지는지 구한다. 회별 표는 `captures/error_map.csv`로 저장된다.

### 순서

1. 물체 윗면 중심에 + 표시를 붙인다.

2. 물체 자리와 각도를 바꾸고 D5 1_capture_scene.py, 2_pick_target.py와 D6 2_to_base.py를 다시 실행한 뒤 물체 위로 보낸다. 자리는 1회가 작업 범위 가운데, 2\~5회가 네 모서리 쪽(작업 범위 가장자리에서 안쪽으로 20 mm쯤)이다. 실습실 작업 범위가 X 200 mm × Y 100 mm(강사 장비 예)면 가운데에서 모서리 쪽까지 약 ±80 mm × ±30 mm라, 작업대에 테이프로 5곳을 먼저 표시한다. 모서리 쪽 자리가 거부되면 안쪽으로 10 mm씩 옮긴다. 도착하면 목표 X, Y가 `captures/move_log.csv`에 한 줄 덧붙는다. 다 잰 뒤 Enter를 누르면 로봇이 홈 포즈로 돌아오고, 돌아온 뒤에 다음 회의 D5 촬영을 한다(사진은 홈 포즈에서 찍는다).

```bash
cd ../D5
python 1_capture_scene.py
python 2_pick_target.py
cd ../D6
python 2_to_base.py
python 3_move_above.py real
```

3. 끝단이 멈추면 바로 위에서 내려다보고, 끝단 바로 아래와 + 사이를 잰다. 다 잴 때까지 Enter를 누르지 않는다(누르면 홈 포즈로 돌아간다). ΔX = 끝단 위치 − 물체 중심이고, 부호는 작업대의 베이스 +X, +Y 화살표 기준이다. 잰 값은 회마다 `submit.py` 맨 위 `ERROR_DX_MM`, `ERROR_DY_MM`의 해당 자리에 숫자로 넣는다. 이어서 줄자를 끝단 옆에 세워 끝단 아래에서 물체 윗면까지 높이를 잰다. 목표는 `CLEARANCE_MM`(100 mm)이고 잰 값은 `HEIGHT_RULER_MM`의 해당 자리에 넣는다.

> 참고: 2단계 통과 기준(5회 모두 거리가 몇 mm 이내여야 하는지)은 강사가 칠판에 적는다. 그 값(mm)을 `submit.py`의 `PASS_LIMIT_MM`에 넣는다. 5회 중 기준을 넘은 회가 있으면 `6_error_map.py`가 넘은 회 수를 출력한다.

> 참고: 로봇을 기다리는 동안 연습 장면으로 `python 2_to_base.py sample`을 실행해 볼 수 있다. D5의 연습 target.json(`code/D5/captures/sample/target.json`)을 읽고, 조 파일이 실습실 값이어도 결과를 항상 practice true로 만든다. `base_log.csv`에도 practice true 줄로 쌓여 `2_to_base.py`의 검산 출력에서 세지 않고, `3_move_above.py real`은 그 `base_target.json`을 거부한다. 다만 `base_target.json` 파일 자체는 덮어쓰므로, 로봇을 움직이기 전에 실제 target.json으로 `python 2_to_base.py`를 다시 실행한다.

4. 5회가 끝나면 마지막(5회째) 자리 그대로 둔다. 물체도 `base_target.json`도 바꾸지 않는다. 같은 자리 반복 3번, 높이 50 mm 2번을 한다. 5회째와 같은 방법으로 ΔX, ΔY를 재고 `submit.py`의 `REPEAT_DX_MM`, `REPEAT_DY_MM`(3개씩), `LOW_DX_MM`, `LOW_DY_MM`(2개씩)에 넣는다. 도착하고 자로 재는 동안 Enter를 누르지 않고, 끝나면 Enter로 홈 포즈로 돌아간다. 매번 비상정지 옆 사람과 주변을 확인한다.

```bash
python 3_move_above.py real repeat
python 3_move_above.py real repeat
python 3_move_above.py real repeat
python 3_move_above.py real low
python 3_move_above.py real low
```

> 참고: `repeat`는 D5 촬영을 다시 하지 않는다. 로봇이 홈 포즈에서 출발해 같은 목표로 간다. 같은 목표인데 ΔX, ΔY가 매번 다르면 로봇 도착과 자로 재는 방법이 흔들리는 것이다. 이 흔들림보다 작은 오차는 보정으로 줄일 수 없다. 실습실 로봇이 같은 목표로 다시 가는 도착 오차는 0.04\~0.13 mm(강사 장비 실측)라, 자 눈금 0.5 mm 안에서 같은 값이 세 번 나오는 것이 정상이다. 그러면 5회 오차는 흔들림이 아니라 치우침이고 보정으로 줄일 수 있다.

> 참고: `low`는 같은 X, Y에서 끝단만 50 mm로 낮춘다. 목표 X, Y는 같고 높이만 다르다. 눈이 비껴 보는 시차와 끝단이 수직에서 기운 오차는 높이에 비례하고, 변환 값(내부 파라미터, T_base_cam)의 오차는 높이와 상관없다. 끝단이 수직에서 1°만 기울어도 어긋남이 높이 100 mm에서 1.7 mm, 50 mm에서 0.9 mm다(높이 · tan 1°). 실습실 오차가 1\~3 mm이면 이 차이가 자 눈금 0.5 mm 단위로 겨우 읽힌다 [추정]. 거의 같으면 변환 값의 오차로, 절반 가까이 줄면 시차나 끝단 기울기로 읽는다.

5. 오차 지도를 만든다. 연습값으로 먼저 모양을 보고, 우리 5회로 다시 실행한다. 빈칸 1곳(기울기 줄)을 채운다. `submit.py`의 ERROR_DX_MM, ERROR_DY_MM, HEIGHT_RULER_MM 5개씩이 채워져 있어야 한다.

```bash
python 6_error_map.py sample
python 6_error_map.py
```

### 실행 결과

연습 장면 0\~4번의 베이스 좌표:

```text
0  u 827.1  v 654.9  →  X 423.6  Y  -34.7  Z  24.1 mm
1  u 853.7  v 471.1  →  X 457.9  Y  -40.5  Z  25.0 mm
2  u 901.0  v 439.5  →  X 462.3  Y  -48.6  Z  24.9 mm
3  u 304.4  v 159.4  →  X 514.1  Y   61.5  Z  37.9 mm
4  u 217.0  v 318.5  →  X 484.9  Y   77.9  Z  38.2 mm
```

위 표와 이동 목표는 **마스크 안의 점 전체**로 구한다. X, Y는 각각 중앙값, Z는 95% 백분위다. 0번은 (423.6, −34.7, 24.1) mm다. 물체 높이는 다섯 자리 모두 31.3\~31.9 mm로 비슷하지만 작업대가 기울어 있어 Z는 24.1\~38.2 mm로 다르다.

반면 `t17_radial.py`, `6_error_map.py sample`, `5_make_offset.py sample`의 연습 X, Y는 **중심 한 점** 기준이다. 0번은 (423.8, −34.4) mm다. `base_target.json`에서 한 점은 `one_point_mm`, 이동 목표는 `x_mm`, `y_mm`, `z_mm`로 구분한다.

### 저장되는 파일

회마다 `captures/move_log.csv`에 목표 X, Y, Z와 이동 종류(`kind`: trial, repeat, low, offset)가 남는다. `6_error_map.py`가 회별 표를 `captures/error_map.csv`로 저장한다. 자로 잰 ΔX, ΔY와 통과 기준은 `submit.py` 변수에 넣는다. `6_error_map.py`가 회별 거리 √(ΔX² + ΔY²)와 5회 평균, 최대 거리를 계산해 보여 준다.

### 실물 측정: 작업 범위 가장자리까지 남은 거리

로봇은 필요 없다. 각 회의 목표 X, Y는 `captures/move_log.csv`에 남는다. 이동 전에는 `base_target.json`의 `x_mm`, `y_mm`이고, 이 파일은 회마다 새 값으로 바뀐다.

1. 회마다 X와 Y가 작업 범위 네 가장자리(X 하한·상한, Y 하한·상한)까지 몇 mm 남았는지 계산해, 가장 작은 값을 구한다. 작업 범위는 robot.json의 `workspace_mm`이고, 연습 값은 X 250\~750 mm, Y −350\~350 mm, 강사 장비 예는 X −280\~−80 mm, Y 220\~320 mm다.
2. 남은 거리가 가장 작은 회를 고르고, 그 회의 거리가 다른 회보다 큰지 본다.

`6_error_map.py`의 「가장자리까지」 열이 같은 값을 보여 준다. 손으로 구한 값과 맞춰 보고, 작업 범위 가장자리에 가장 가까운 회가 어느 회인지 확인한다.

> 교훈: 작업 범위 가장자리에 가까운 회의 거리가 다른 회보다 크면, 오차가 물체 자리에 따라 달라진다는 뜻이라 원인 표의 「카메라 아래에서 멀수록 커진다」(fx·fy, 카메라 Z축 둘레 회전)를 의심한다. 가장자리 자리가 거부될 수 있다는 점은 D7 「가장자리 자리 점검」에서 다시 본다.

### 실물 측정 2: 오차 지도 읽고 원인 가르기

로봇은 필요 없다. 순서 5의 `6_error_map.py` 출력(우리 5회)과 순서 4의 두 값으로 푼다.

1. 「읽는 법」 첫 줄은 5회 ΔX, ΔY의 평균으로 구한 치우침 크기를 5회 평균 거리와 비교한다. 70% 이상이면 오차가 한 방향으로 몰렸는지 본다. 각 자리에서 같은 양만큼 벗어났다는 뜻도, 그만큼 줄어든다는 뜻도 아니다.
2. 기울기(카메라에서 100 mm 멀어질 때 거리가 커지는 양)가 참고 기준 1 mm 이상이면 「카메라 아래에서 멀수록 커진다」(fx·fy, 카메라 Z축 둘레 회전)다. 5회 거리 차가 자 눈금 0.5 mm의 2배보다 작으면 `6_error_map.py`가 모양을 가릴 수 없다고 출력한다. 그때는 「자리와 상관이 작다」로 읽는다.
3. 같은 자리 반복 3번의 흔들림(ΔX 범위, ΔY 범위)과 5회 평균 거리를 비교한다. 평균 거리가 흔들림보다 크면 오차는 치우침이다.
4. 높이 100 mm와 50 mm의 거리를 비교한다. 거의 같으면 변환 값의 오차, 절반 가까이 줄면 시차나 끝단 기울기 쪽이다.
5. 높이 오차(줄자 − 100 mm) 평균이 0에서 얼마나 먼지 본다. 3 mm보다 크면 `z_mm`나 끝단 길이 설정(TCP)을 먼저 의심한다는 점을 말로 정리한다.

평균 치우침 비율, 기울기, 흔들림과 평균 거리, 100 mm와 50 mm의 거리, 의심할 곳을 화면에서 짚어 보고 실습 5의 원인 고르기에서 다시 쓴다. 연습 값(`6_error_map.py sample`)의 기울기는 +5.1 mm / 100 mm로 일부러 크게 만들었다(가상의 ΔX, ΔY라서). 실습실 예상 오차는 1\~3 mm다 [추정: 카메라가 손목에 달려 있던 때의 보정 검증 중앙값 0.93 mm, 최대 2.21 mm에 검출 1 px ≈ 0.2 mm와 자 눈금 0.5 mm를 더한 값. 고정 카메라로 다시 보정한 뒤의 흩어짐은 `T_base_cam.json`의 `err_mm`로 확인한다]. 이 크기에서는 자리에 따른 모양이 노이즈에 묻힐 수 있으므로, 기울기는 참고로만 읽는다.

> 교훈: 5회 거리 하나만으로는 원인을 못 가린다. 평균 치우침, 자리에 따른 기울기, 같은 자리 흔들림, 높이에 따른 변화가 있어야 이동 성분 t·카메라 기울기, fx·fy·카메라 Z축 둘레 회전, 측정 방법을 나눌 수 있다.

### 도전 (10분)

`t12_worst_trial.py`를 복사해 dist를 `python 6_error_map.py` 거리 표의 우리 조 5회 거리로 바꾼다. t12가 고른 가장 큰 회 번호가 거리 표에서 가장 큰 회와 같은지, 그 회를 뺀 나머지 4회 중 최대가 몇 mm인지 확인한다. 원본 t파일은 고치지 않는다.

## 실습 5. 오차 원인 정리하고 결과 보고 (16:00–17:20)

목표: 5회 결과에서 오차의 방향과 크기를 보고 원인을 추정한다. 오늘은 T_base_cam을 다시 만들지 않는다(홈 포즈를 바꾸지 않는다).

시간: 필수 84분 / 전체 97분 (더 해 보기 8분, 도전 5분 포함). 16:00–17:20 중 15분은 쉬는 시간이다.

| 순서 | 파일 | 난이도 | 빈칸 | 진행 체크포인트 | 분 |
|---|---|---|---|---|---|
| 1 | `t13_mean_error.py` | 4 | ΔX 부호가 5회 모두 같은지 | `ΔX 평균 +4.8 mm  ΔY 평균 +0.1 mm  최대 거리 5.5 mm`, `ΔX 부호: 모두 같음`이 나온다 | 5 |
| 2 | `t16_offset_sign.py` | 3 | 평균에 마이너스를 붙이기 | `보정값 X -4.8 mm  Y -0.1 mm`, `목표 X 423.8 → 419.0,  Y -34.4 → -34.5`가 나온다 | 3 |
| 3 | `5_make_offset.py sample`, `3_move_above.py offset` (연습) | 4 | 평균의 부호를 뒤집은 값 (`correction_mm`) | `저장: captures/mm_error.json (평균 4.76 mm, 최대 5.99 mm), offset.json (X -4.52, Y -0.64 mm)`, `보정: 목표 X 423.6 → 419.1  Y -34.7 → -35.3 mm`가 나온다(연습 값) | 6 |
| 4 | 실물 측정 | — | 아래 「실물 측정: 원인 줄 고르고 근거 말하기」 | 원인 표의 줄 하나와 근거 숫자 세 개를 `6_error_map.py` 출력에서 짚을 수 있다 | 15 |
| 5 | `5_make_offset.py` (실습실 값) | — | 위 빈칸 그대로 | 출력의 평균, 최대가 `6_error_map.py`의 값과 같고 `offset.json`의 practice가 false다 | 3 |
| 6 | `3_move_above.py real offset` 3번 | — | 물체를 회 1, 2, 3의 자리에 다시 놓고 D5 → `2_to_base.py` → 이동. 이동 전에 출력되는 「보정」 줄을 먼저 읽고, 검사 통과 후, 비상정지 옆 사람 확인 후에만 실행 | `submit.py`의 OFFSET_DX_MM, OFFSET_DY_MM에 숫자가 3개씩 있다 | 10 |
| 7 | `python 6_error_map.py` | — | 회 1\~3 보정 전 → 후 줄 | `회 1~3 거리 보정 전 → 후` 줄이 나온다 | 3 |
| 8 | 실물 측정 2 | — | 아래 「실물 측정 2: 남은 오차 읽기」 | 보정 뒤 남은 오차의 성격을 출력에서 읽어 말할 수 있다 | 6 |
| 9 | 가장 큰 거리 회의 `../D5/captures/target.png` | — | 아래 「실물 측정 3: 가장 큰 회의 검출」 | 그 회 `target.png`의 검출이 어떻게 틀렸는지 화면에서 말할 수 있다 | 5 |
| 10 | 오차 사슬 읽기 | — | 아래 「오차 사슬 읽기」 | 단계별 `mm_error.json`의 평균, 최대를 화면에서 읽었고 가장 큰 단계를 말할 수 있다 | 5 |
| 11 | 조 파일 3개와 D5 `target.json`을 조원 모두의 `code/D6`, `code/D5`에 같은 값으로 맞추고 `2_to_base.py` 다시 실행 (로봇은 움직이지 않는다) | — | 빈칸 없음 | 조원 모두 같은 베이스 좌표 X, Y, Z가 출력되고 실습 4 마지막 회와 같다. 다르면 달라진 파일을 찾는다 | 10 |
| 12 | `t28_base_angle.py` | 3 | R @ d_cam | `사진  +0.0° → … 접으면 +90.0°`, `사진 +30.0° → … 접으면 +60.0°`가 나오고 마지막 줄이 `사진  -9.5° → 베이스에서 본 방향 (+0.17, -0.99) →   -80.5° → 접으면 -80.5°`다 | 4 |
| 13 | 실물 측정 4 | — | 아래 「실물 측정 4: D7에 넘길 베이스 각도」 | 우리 조 `base_target.json`의 `yaw_base_deg`를 읽었고, 작업대에서 본 물체 긴 변의 방향(부호)과 같다 | 6 |
| 14 | `t19_offset_residual.py` | 3 | 더 해 보기: 5회에서 각 축의 평균을 빼고 보정값을 다시 구한다 | 평균 거리 4.76 → 1.64 mm, 같은 5회로 구한 두 번째 보정값은 X, Y 모두 0.00 mm다 | 4 |
| 15 | `t20_trend_after_offset.py` | 4 | 더 해 보기: `np.polyfit`의 1 mm당 기울기를 100 mm당으로 바꾼다 | 보정 전 +5.1 mm, 보정 뒤 +0.7 mm다. 거리순으로 그린 막대에서 예외를 한 쌍 찾는다 | 4 |
| 16 | 체크포인트 확인 | — | `python submit.py`를 실행한다. 강사가 조를 돌며 위 화면을 본다 | `python submit.py`의 「실습 5」 항목이 모두 「통과」다. 위 1\~13의 체크포인트(더 해 보기 14, 15번 제외)가 화면, 파일에 있다 | 3 |

필수 확인을 마치고 시간이 남으면 [t26](#t26-보정에-쓰지-않은-자리에서-시험하기)과 [t27](#t27-평균을-줄이는-선택과-최악의-한-번을-줄이는-선택)을 푼다(발표자료 110–115쪽). 두 문제는 별도 제출하지 않는다.

예제 코드: `5_make_offset.py`, `3_move_above.py`. `6_error_map.py`의 5회 표로 계산한다.

### 주요 함수와 역할

- `t16_offset_sign.py`: 끝단 − 물체 중심(ΔX, ΔY)의 평균에 마이너스를 붙인 값이 목표에 더할 보정값이다. 빈칸은 이 한 줄이다.
- `correction_mm()`, `write_files()` (5_make_offset.py, 빈칸 1곳): 5회의 ΔX, ΔY로 보정값을 구하고 `captures/mm_error.json`(5회 각각의 거리, 평균, 최대)과 `offset.json`(`dx_mm`, `dy_mm`, `n`, `practice`)을 저장한다. `sample`을 주면 연습 값으로 만들고 practice가 true다. `../D2/captures/mm_error.json`, `../D5/captures/mm_error.json`이 있으면 평균·최대를 같이 보여 준다.
- `load_offset()` (3_move_above.py): `real offset`으로 실행하면 `offset.json`의 보정값을 목표 X, Y에 더한다. 연습 값(practice true)이면 실습실 로봇으로는 거부한다.

### 순서

1. `python 6_error_map.py`를 실행해 5회 표와 `ΔX 평균 … 평균 거리 … 최대 거리` 줄을 화면에 둔다. 아래 원인 고르기와 실물 측정이 이 출력을 쓴다.

2. 아래 원인 표에서 맞는 줄을 고른다.

3. 조가 실습 1\~4에서 쓴 조 파일 3개와 D5 `target.json`을 조원 모두에게 같은 값으로 맞춘다(조 파일은 code/D6에, target.json은 code/D5에). robot.json의 홈 포즈도 같아야 한다. D7부터 이 파일과 robot_io.py를 그대로 쓴다.

4. 조원 모두 `2_to_base.py`를 한 번 실행한다. 「연습 파일로 계산합니다」 줄이 나오지 않는지, 베이스 좌표가 실습 4 마지막 회와 같은지 본다. `captures/base_log.csv` 마지막 줄과 `move_log.csv`의 마지막 이동 목표 X, Y를 직접 비교한다. 로봇은 움직이지 않는다.

5. 4번 출력의 「베이스 각도」 줄을 읽는다. `t28_base_angle.py`를 풀고 아래 「실물 측정 4」에서 우리 조 물체의 각도를 실물과 맞춰 본다. D7이 이 각도로 그리퍼가 무는 방향을 정한다.

6. 연습 값으로 오차 파일과 보정값을 만들어 보고, 보정이 어떻게 적용되는지 연습 로봇으로 본다. 빈칸 1곳(`correction_mm`)을 채운다.

```bash
python 5_make_offset.py sample
python 3_move_above.py offset
```

> 참고: 연습 값은 실습 4의 연습 장면 5곳과 가상의 오차다. 자로 잰 값이 아니다. 결과 `offset.json`과 `captures/mm_error.json`에 practice true가 붙고, 실습실 로봇은 이 값으로 움직이지 않는다(`3_move_above.py real offset`이 거부한다).

7. 우리 5회로 다시 만든다. 실습 4가 끝나 `submit.py`의 `ERROR_DX_MM`, `ERROR_DY_MM`가 채워져 있고 `move_log.csv`에 5회 측정 이동이 있어야 한다. 끝나면 `offset.json`을 조원 모두와 D7에서 쓸 노트북에 나눈다.

```bash
python 5_make_offset.py
```

8. 보정을 적용해 3번 이동한다. 실습 4의 회 1, 2, 3 자리에 물체를 다시 놓고 D5 → `2_to_base.py`를 실행한 뒤 이동한다. 이동 전에 출력되는 「보정: 목표 X a → b」 줄을 먼저 읽는다. 매번 ΔX, ΔY를 재서 `submit.py`의 `OFFSET_DX_MM`, `OFFSET_DY_MM`(3개씩)에 넣고, 비상정지 옆 사람과 주변을 확인한다.

```bash
cd ../D5
python 1_capture_scene.py
python 2_pick_target.py
cd ../D6
python 2_to_base.py
python 3_move_above.py real offset
```

9. `python 6_error_map.py`를 다시 실행해 마지막에 출력되는 「회 1\~3 거리 보정 전 → 후」를 본다.

### 원인 표와 조 파일

| 5회 결과에서 보이는 것 | 의심할 곳 | `5_make_offset.py` 보정 |
|---|---|---|
| 모든 회가 같은 방향·비슷한 크기로 벗어난다 | extrinsic 이동 성분 t, 카메라 방향 R의 X·Y축 기울기, cx·cy | 지워진다 |
| 카메라 바로 아래에서 멀수록 거리가 커진다 | fx·fy, 카메라가 보는 축(Z축) 둘레 회전(R) | 남는다 |
| 한 회만 크게 벗어난다 | 1단계 검출 (그 회의 captures/target.png) | — |
| 끝단이 +와 반대쪽으로 간다 | 축 방향, 행렬 방향 | — |

| 조 파일 | 어디서 |
|---|---|
| intrinsics.json | 1_save_intrinsics.py |
| T_base_cam.json | `1_save_home.py real` (홈 포즈 @ `eye_in_hand.json`의 T_flange_cam) |
| robot.json | `1_save_home.py real`이 `robot_template.json`으로 만들고 홈 포즈, 끝단 자세, 최저 높이, 작업 범위를 채운다. 홈 포즈나 빈 작업대 depth가 바뀌면 다시 실행한다 |

세 파일의 practice가 false인지, T_base_cam.json에 보정 방식(setup)이 적혀 있는지, robot.json에 홈 포즈가 있는지는 `python submit.py`의 「실습 1」이 본다.

> 참고: 모든 회가 같은 방향으로 벗어나면 사진을 로봇이 홈 포즈일 때 찍었는지, 손-눈 보정 뒤 카메라를 건드리지 않았는지도 본다.

### 실물 측정: 원인 줄 고르고 근거 말하기

로봇은 필요 없다. 실습 4의 우리 조 5회 결과(`6_error_map.py`의 표)로 푼다.

1. 위 원인 표에서 맞는 줄을 고른다.
2. 근거 숫자를 2개 찾는다. 예: 5회 중 몇 회에서 ΔX가 같은 부호인가, 평균 치우침이 평균 거리의 몇 %인가, ΔX 평균과 ΔY 평균은 얼마인가.
3. 그 원인이 맞다면 다음에 어느 파일의 어느 값을 확인할지 한 줄로 정한다.

고른 원인, 근거 숫자, 다음에 확인할 것을 말로 정리한다.

> 교훈: 5회가 벗어나는 방향과 크기의 모양이 원인을 가려낸다. 모든 회가 같은 양이면 이동 성분 t·카메라 기울기·cx·cy, 카메라 아래에서 멀수록 커지면 fx·fy·Z축 둘레 회전, 한 회만 크면 1단계 검출을 먼저 확인한다. 이 근거와 `offset.json`을 활동 A1에서 D7 수업으로 넘긴다.

### 실물 측정 2: 남은 오차 읽기

로봇은 필요 없다. 순서 8, 9의 결과와 실습 4의 `6_error_map.py` 출력으로 푼다.

1. `회 1~3 거리 보정 전 → 후` 줄에서 같은 세 자리의 평균 거리를 비교한다. 보정 전 평균에서 보정 후 평균을 뺀 값이 양수면 줄었고 음수면 늘었다. 5회 평균 치우침은 보정값을 정할 때 쓴 값이다. 예를 들어 t19에서 평균 치우침은 √(4.52² + 0.64²) ≈ 4.57 mm지만, 같은 5회로 다시 계산한 평균 거리 감소량은 4.76 − 1.64 = 3.12 mm다(표시값 기준). 이 계산은 실측 3회와 구분한다.
2. 보정 뒤 거리가 가장 큰 자리를 찾는다. 카메라 바로 아래에서 먼 곳일수록 큰 경향이 있으면 fx·fy나 카메라 Z축 둘레 회전을 확인한다.
3. 같은 자리에서 3번 반복해 잰 ΔX, ΔY도 비교한다. 차이가 작으면 자 눈금과 측정 자세를 먼저 확인한다. 이 결과만으로 로봇의 반복 정밀도를 단정하지 않는다.
4. 원인 표에서 처음 고른 설명이 맞는지 다시 본다. 평균 거리 변화, 보정 뒤 최대 거리, 같은 자리에서 반복한 측정값을 근거로 삼는다.

활동 A1에서 화면에 나온 세 값과 강사 설명을 대조한다.

> 교훈: 보정은 모든 자리에 같은 값을 더하는 것이라 모든 자리에 같은 양인 오차(이동 성분 t, 카메라 기울기, cx·cy)를 지운다. 자리마다 다른 오차(fx·fy, Z축 둘레 회전)는 남는다. 남은 값이 곧 다음에 고칠 곳(`T_base_cam`의 방향, 내부 파라미터)을 알려 준다.

### 실물 측정 3: 가장 큰 회의 검출

로봇은 필요 없다. 5회 중 거리가 가장 큰 회의 D5 `captures/target.png`를 연다(그 회의 사진이 이미 지워졌으면 같은 자리에 물체를 놓고 `2_pick_target.py`를 다시 실행한다).

1. 그 회에서 검출이 어떻게 틀렸는지(윤곽이 물체와 얼마나 어긋났나, 다른 물체를 골랐나) 말로 정리한다. D5에서 정리한 실패 이름이 있으면 그 이름을 붙인다.
2. 검출이 맞았다면 원인 표의 「한 회만 크게 벗어난다」가 아니라고 말하고 다른 줄을 고른다.

검출이 맞았는지 틀렸는지는 화면의 `target.png`로 확인한다.

### 실물 측정 4: D7에 넘길 베이스 각도

로봇은 움직이지 않는다. 조 파일을 맞춘 뒤 실행한 `2_to_base.py` 출력과 `base_target.json`으로 푼다. 사진을 다시 찍지 않는다.

1. `base_target.json`에서 `image_angle_deg`(사진 속 긴 변 각도)와 `yaw_base_deg`(베이스 각도)를 읽는다. 연습 값은 −9.5°와 −81.1°다. `yaw_base_deg`가 null이면 퍼짐 비가 1.2보다 작아 둥근 물체로 본 것이다. 그때는 물체가 실제로 둥근지, 마스크가 물체 일부만 덮었는지 D5 `captures/target.png`에서 보고 2\~4번은 건너뛴다.
2. 작업대에서 물체의 긴 변이 베이스 +X 화살표에서 +Y 쪽으로 돌아가 있으면 각도가 양수, −Y 쪽이면 음수다. 눈으로 본 부호와 크기(0°, 45°, 90° 중 어디에 가까운가)를 먼저 말하고 `yaw_base_deg`와 비교한다.
3. 물체를 −Y 쪽으로 30° 더 돌려 놓는다면 값이 어떻게 될지 계산한다. 연습 값이면 −81.1° − 30° = −111.1°가 아니라 68.9°다. 길쭉한 물체는 180° 돌려도 같은 모양이라 −90 초과 90 이하로 접기 때문이다(t28의 `fold_half_turn`).
4. D7은 이 각도에 90°를 더해 짧은 변을 무는 방향을 정한다(연습 −81.1° → 8.9°). 우리 조 값으로 같은 계산을 해 본다.

눈으로 본 방향과 `yaw_base_deg`의 부호가 같고, 4번에서 구한 값을 말할 수 있으면 체크포인트를 통과한다.

> 교훈: 사진 속 각도와 베이스 각도는 카메라가 달린 방향에 따라 부호도 크기도 다르다(연습 −9.5° → −81.1°). 로봇에 넘기는 값은 베이스 각도다. 사진 각도를 그대로 넘기면 그리퍼가 엉뚱한 방향으로 돈다.

### 오차 사슬 읽기

아래 표의 「읽는 곳」 파일을 열어 D6까지 평균, 최대를 화면에서 읽는다. 따로 적지 않는다. D7, D9의 칸은 그날 같은 방법으로 읽는다.

| 단계 | 무엇의 오차 | 읽는 곳 |
|---|---|---|
| D2 | 높이 지도 높이 오차 | `../D2/captures/mm_error.json` |
| D5 | 물체 위치 오차 | `../D5/captures/mm_error.json` |
| D6 보정 전 | 끝단 − 물체 중심 5회 | `captures/mm_error.json` |
| D6 보정 후 | 보정 이동 3회 | `6_error_map.py`의 「보정 전 → 후」 |
| D7 | 보정을 적용한 도착 위치 | D7 `captures/mm_error.json` |
| D9 | 최종 위치 | D9 `captures/mm_error.json` |

D2\~D6는 `5_make_offset.py`가 앞의 두 줄(D2, D5 파일)을 읽어 평균, 최대를 출력한다. 파일이 없거나 practice가 true면 그 단계는 「연습」이나 「없음」이다. 이 표로 어느 단계의 오차가 가장 큰지 보고, 다음 날 줄일 단계를 정한다.

D7의 `2_move_path.py`는 오늘 만든 `code/D6/offset.json`을 읽어 경유점에 더한다. 그래서 `offset.json`이 practice가 false인지, 값이 우리 5회 평균에서 나온 것인지 `captures/mm_error.json`과 `offset.json`을 열어 본다.

### 더 해 보기: 같은 5회로 다시 보정하면? (8분)

로봇을 움직이지 않는다. 아래 값은 **같은 연습값 5개로 계산한 예상치**다. 순서 8에서 새로 잰 보정 후 3회와 구분한다.

1. `python t19_offset_residual.py`를 실행한다. 보정 뒤 ΔX와 ΔY의 평균은 각각 0인데 왜 평균 거리는 1.64 mm일까? 0번과 3번에서 부호가 반대인 값을 찾고, 거리에도 부호가 있는지 확인한다.
2. `python t20_trend_after_offset.py`를 실행한다. 보정 뒤 막대에서 43.2 mm와 49.6 mm 자리를 비교한다. 기울기가 양수여도 더 먼 자리의 오차가 더 작을 수 있다.
3. 시간이 더 남으면 `captures/error_map.csv`의 `x_mm`, `y_mm`를 `xy`에, `dx_mm`, `dy_mm`를 `d`에 같은 행 순서로 넣는다. `cam_x`, `cam_y`도 우리 조 `T_base_cam`의 첫째·둘째 행 마지막 값으로 바꾼다. 다시 실행해 기울기의 부호와 가장 큰 오차가 난 자리를 비교한다. 다섯 자리가 카메라 바로 아래에서 모두 같은 거리라면 기울기를 구할 수 없다.

### 도전 (5분)

`6_error_map.py`를 한 번 더 실행해 평균 오차와 최대 오차, 보정으로 줄어든 mm와 남은 mm가 화면에서 어디에 나오는지 짚어 본다. 활동 A1에서 강사 설명과 맞춰 본다.

## 활동 A1. 오차 결과 정리 (17:20–17:40)

강사가 조 몇 곳의 `6_error_map.py`, `5_make_offset.py` 출력을 화면에 띄워 오차 사슬을 설명한다. 조는 발표하지 않는다. 설명은 평균 오차와 최대 오차, 고른 원인과 근거, 보정으로 줄어든 mm와 남은 mm, D7에 알릴 점 순서다. 조는 자기 화면에서 같은 값을 찾아 강사 설명과 맞춰 보고, 달라 보이는 값이 있으면 강사에게 묻는다. 강사가 조를 돌며 화면을 본다. 끝으로 `python submit.py`의 마지막 줄이 「모두 통과」인지 본다.

### 더 해 보기: 검출과 카메라 방향 중 무엇을 먼저 고칠까? (10분)

강사 화면과 대조를 마친 조만 한다. 실습실 설정은 건드리지 않고 `t21_error_budget.py`의 가정만 바꾼다.

1. 검출 5 px, 카메라 방향 0.5°, 자 눈 읽기 1 mm를 가정한다. 세 오차가 같은 축에서 같은 쪽으로 더해질 때의 합을 구한다. 다음으로 오차의 평균이 각각 0이고 서로 독립이며 각 크기가 표준편차라고 가정한다. 이때 합의 표준편차는 각 크기의 제곱을 더한 뒤 제곱근을 취한 값이다.
2. 빈칸을 채우고 `python t21_error_budget.py`를 실행한다. 두 가정에서 각각 4.82 mm와 3.21 mm가 나오는지 확인한다.
3. 검출만 1 px로 줄인 경우와, 검출을 5 px로 되돌리고 방향만 0.1°로 줄인 경우를 따로 실행한다. 어느 쪽이 합의 표준편차를 더 줄였는지 두 숫자로 설명한다.

실습 5의 4.76 mm는 평면에서 구한 평균 거리다. 이 값과 한 축의 표준편차를 비교해 한쪽으로 치우쳤다고 판단하지 않는다. 치우친 방향은 5회의 ΔX, ΔY 평균에서 확인한다.

## 심화 실습

필수를 마쳤거나 장비 차례를 기다릴 때 **한 문제씩 골라** 푼다. 제출 조건에는 포함하지 않는다. 비상정지를 맡은 사람은 로봇이 움직이는 동안 화면을 보지 않는다. 아래 문제는 전부 가상 데이터로 풀며 조 파일과 로봇 설정은 바꾸지 않는다.

| 고르는 시점 | 문제 | 확인할 것 | 덱 |
|---|---|---|---|
| 설명 1 뒤 | t22, t23 | 픽셀을 복원해도 놓치는 오류, 깊이에 따른 위치 변화 | 13–20쪽 |
| 실습 2 뒤 | t24 | 베이스 좌표를 카메라 좌표로 되돌리는 순서 | 46–49쪽 |
| 설명 4 뒤 | t25 | 거리가 같은 조의 측정 기록을 부호로 구분하기 | 83–88쪽 |
| 실습 5 | t26, t27 | 새 자리에서 보정 검증하기, 보정 후보 고르기 | 110–115쪽 |

한 문제의 기본 순서는 **예측 → 빈칸 채우기 → 출력 대조 → 조건 바꾸기**다. 시간이 짧으면 출력 대조까지 한다. 변형은 파일 사본에서 한다. 마지막에 조원끼리 바꾼 조건, 예상과 달랐던 숫자, 그 숫자로 내릴 수 있는 결론을 한 줄씩 비교한다.

### t22. 픽셀로 되돌아오면 초점거리가 맞을까?

1. `u = 827.1`일 때 초점거리를 두 배로 넣으면 X가 어떻게 달라질지 적는다. 돌아올 때도 두 배를 쓰면 원래 픽셀을 찾을 수 있을까?
2. `t22_pixel_roundtrip.py`에서 X를 다시 가로 픽셀로 바꾸는 한 줄을 채운다. `python t22_pixel_roundtrip.py`를 실행한다.
3. **출력 대조:** X가 34.4 mm와 17.2 mm로 다른데도 두 경우 모두 왕복 차이가 0.00 px다. 돌아올 때만 원래 초점거리를 쓰면 차이가 −93.55 px다.
4. **변형:** 세 번째 조합에서 `u`를 452.9, 640.0, 827.1로 바꾼 세 줄을 비교한다. 오차의 부호가 바뀌는 지점을 찾는다. 중심 하나만 시험하면 어떤 오류가 보이지 않는지 설명한다. 이어서 사본의 조합 목록에 `(1992.76, 1811.6)`을 추가한다. 실습 2 `4_fault_inject.py`의 「fx를 10% 크게」와 같은 고장이다. 양쪽 끝의 왕복 차이가 ±17.01 px인지 확인하고, 두 배 고장의 ±93.55 px와 비교한다. 실제 길이를 아는 두 표시가 있다면 무엇과 무엇을 비교할지도 적는다.

### t23. 깊이가 10 mm 틀리면 가로 위치도 10 mm 틀릴까?

1. 사진의 왼쪽·중심·오른쪽에 점을 하나씩 그린다. 깊이가 늘어날 때 세 점의 카메라 X가 어느 방향으로 바뀔지 화살표로 표시한다.
2. `t23_depth_shift.py`에서 깊이를 바꾼 뒤의 X를 계산한다. `python t23_depth_shift.py`를 실행한다.
3. **출력 대조:** 깊이가 10 mm 늘면 왼쪽부터 ΔX가 −1.03, 0.00, +1.03 mm다. 깊이가 10 mm 줄면 양끝의 부호가 바뀐다. 중심에서 X가 그대로여도 Z는 달라진다.
4. **변형:** 깊이 차이를 +20 mm로 바꿔 표를 다시 만든다. 다음에는 깊이 차이를 +10 mm로 돌리고 `u = 1014.2`를 추가한다. 처음보다 픽셀 간격을 두 배로 키우는 것과 깊이 차이를 두 배로 키우는 것이 ΔX에 어떤 영향을 주는지 비교한다.

### t24. 카메라 위치를 빼는 순서가 왜 중요할까?

1. `base = R @ camera + t`에서 마지막에 적용한 연산을 찾는다. `t`는 베이스 기준으로 적은 카메라 위치다. `R.T`는 회전 행렬의 전치로, 여기서는 회전을 되돌린다.
2. `t24_back_to_camera.py`의 `back`을 채우고 `python t24_back_to_camera.py`를 실행한다.
3. **출력 대조:** 베이스 (423.8, −34.4, 22.3) mm에서 카메라 (34.4, 26.2, 332.7) mm로 돌아온다. 축별 차이는 반올림하면 모두 0 mm다.
4. **변형:** 사본에서 `back`을 `R.T @ base - t`로 바꿔 축별 차이를 기록한다. `t`를 영벡터로 바꾸면 왜 틀린 식도 맞아 보일까? 이어서 `t`를 복구하고 `R`을 아래 90° 회전으로 바꾼다. 원래 식과 `R.T` 대신 `R`을 쓴 식을 비교한다.

```python
R = np.array([[0, -1, 0], [1, 0, 0], [0, 0, 1]])
```

### t25. 평균 거리가 3 mm인 세 조에 같은 보정을 쓸까?

1. ΔY는 모두 0이다. 종이에 −3, 0, +3 mm를 표시한다. `t25_signed_trials.py`에 있는 세 조의 ΔX를 한 회씩 찍고, 어느 조에서만 모두 한쪽에 모이는지 고른다.
2. 부호를 유지한 ΔX 평균을 구해 `python t25_signed_trials.py`를 실행한다.
3. **출력 대조:** 평균 거리는 모두 3 mm인데 평균 ΔX는 A +3.0, B 0.0, C +1.5 mm다. 각 조에서 자기 평균을 빼면 최대 거리는 0.0, 3.0, 4.5 mm가 된다.
4. **변형:** C의 마지막 값을 −3에서 +3으로 바꾼다. 평균 거리는 유지되는데 보정 뒤 최대 거리가 왜 달라지는지 설명한다. 원래 C의 마지막 값이 기록 실수인지 실제 반대 방향 오차인지 구분하려면 사진과 측정 기록에서 무엇을 확인해야 할까? 실제 측정값은 고치지 않는다.

### t26. 보정에 쓰지 않은 자리에서 시험하기

1. 다섯 자리의 ΔX는 +4, +4, +4, +4, −1 mm다. ΔY는 모두 0이다. 5번을 제외하고 만든 보정값을 5번에 더하면 남는 거리가 얼마인지 먼저 구한다.
2. `t26_holdout.py`에서 `train`만 사용해 보정값을 채운다. `python t26_holdout.py`를 실행한다.
3. **출력 대조:** 다섯 자리로 보정하고 같은 자리에서 계산한 최대 거리는 4.00 mm다. 한 자리씩 빼고 그 자리에서 시험하면 1\~4번은 1.25 mm씩, 5번은 5.00 mm가 남는다.
4. **변형:** 마지막 값을 +4로 바꾼 경우와 −6으로 바꾼 경우를 비교한다. 다섯 줄 중 어디가 가장 크게 바뀌었는지 적는다. 한 자리를 제외하는 것은 시험을 위한 구분이지, 불리한 측정값을 버리는 일이 아니다.

실습 5 순서 8의 보정 이동 3회는 보정값을 구한 회 1\~3의 자리에서 다시 잰다. 그래서 「같은 다섯 자리로 계산한」 줄에 해당하는 확인이다. 보정에 쓰지 않은 자리의 시험은 D7 실습 4에서 한다. D7은 물체 자리를 새로 바꿔 5회를 돌고 이 `offset.json`을 더한 채 어긋남을 잰다.

### t27. 평균을 줄이는 선택과 최악의 한 번을 줄이는 선택

1. t26의 원래 다섯 값을 쓴다. 목표에 0, −3, −1.5, −4 mm를 각각 더할 때 가장 멀리 벗어날 자리를 예상한다.
2. `t27_offset_choice.py`에서 각 자리의 보정 뒤 거리를 구한다. `python t27_offset_choice.py`를 실행한다.
3. **출력 대조:** 네 후보 중 평균 거리가 가장 작은 보정값은 −4 mm(평균 1.0 mm), 최대 거리가 가장 작은 보정값은 −1.5 mm(최대 2.5 mm)다.
4. **변형:** 다섯 값의 부호를 모두 바꾸고 후보의 부호도 바꾼다. 바뀌는 숫자와 그대로인 숫자를 구분한다. 조원 한 명은 평균 거리를, 다른 한 명은 최대 거리를 기준으로 후보를 고른 뒤 서로의 선택에서 불리한 숫자를 하나씩 찾는다.

선택 기준에 따라 어느 자리에서 오차가 커지는지 출력에서 확인한다. 실제 보정 파일은 실습 5에서 만든 것을 유지한다. 연습 후보를 `offset.json`에 쓰지 않는다.

−3.0 mm는 `5_make_offset.py`가 쓰는 평균 보정이다. 평균 거리도 최대 거리도 가장 작지 않지만, 거리 제곱의 합은 네 후보 중 가장 작다(0.0부터 차례로 65, 20, 31.25, 25). 한 회만 크게 벗어나면 평균 보정값도 그쪽으로 크게 바뀐다. 그런 회가 있으면 보정 전에 그 회의 사진과 측정 기록을 먼저 확인한다.

## 정리

발표자료 118쪽에서 세 가지를 확인한다.

1. fx를 실제의 2배로 잘못 넣으면 X가 절반이 된다(t01의 도전).
2. 4×4 행렬에 곱할 때 끝에 1을 붙이는 이유는 이동 성분 t가 더해지게 하려는 것이다. 0을 붙이면 회전만 된다(t05).
3. 연습 파일로 계산한 좌표로 실습실 로봇을 움직이면 안 된다. 실습실 카메라와 로봇의 위치가 아닌 값이라 엉뚱한 곳으로 간다.

아래 여섯 가지는 시간이 되면 강사가 덧붙이고, 아니면 혼자 읽어 본다.

1. `3_move_above.py`는 물체 윗면이 아니라 물체 위 CLEARANCE_MM 높이에서 멈춘다. 좌표가 틀렸을 때 내려가면 물체에 부딪히기 때문이다. 위에서 멈추면 오차를 자로 잴 수 있다.
2. 연습 파일로 만든 base_target.json은 `python 3_move_above.py real`이 거부한다. 이 검사가 없으면 카메라가 355 mm 높이에 있다고 가정한 연습 좌표로 실습실 로봇이 움직인다.
3. T_base_cam.json의 이동 성분이 m 단위면 `load_extrinsic()`이 멈춘다. 이 검사가 없으면 카메라 위치가 1000분의 1로 줄어 베이스 좌표가 수백 mm 틀어진다.
4. 홈 포즈가 아닌 자세에서 찍은 사진에 홈 포즈의 T_base_cam을 쓰면 좌표가 자세 차이만큼 틀어진다. `3_move_above.py`는 `require_home()`으로 로봇을 홈 포즈로 돌려놓고 멈춘다.
5. `4_fault_inject.py`에서 fx 10% 고장과 보는 축 둘레 3° 고장은 사진 가운데에서 0 mm이고 가운데에서 멀수록 커진다. 방향 1° 고장과 이동 성분 X 5 mm 고장은 5곳이 같은 값이다. 앞의 둘은 보정으로 못 지우고, 뒤의 둘은 5회 평균을 빼면 지워진다.
6. 실습 5의 보정값은 5회 평균에 마이너스를 붙인 값이고, 모든 자리의 목표에 같은 양으로 더한다. 그래서 모든 자리에 같은 양인 오차는 지워지고, 자리마다 다른 오차(fx·fy, Z축 둘레 회전), 자 눈금 0.5 mm, 검출 오차는 남는다. 남은 값이 다음에 고칠 곳과 측정 한계를 알려 준다.

## 잘 안 될 때

| 증상 | 확인할 것 |
|---|---|
| `submit.py`가 「없음」이나 「범위 밖」을 띄운다 | 그 줄에 적힌 파일이나 값이 아직 없다. 줄 끝 설명에 빠진 것과 다음에 할 일이 적혀 있다 |
| NameError: name '____' is not defined | 빈칸을 아직 채우지 않았다. 카메라 좌표 뒤에 나면 빈칸 2 |
| ../D5/target.json이 없습니다 | D5 2_pick_target.py를 먼저 실행한다. 연습이면 `python 2_to_base.py sample`로 실행하고, D5에서 `python 2_pick_target.py sample`을 먼저 실행한다 |
| intrinsics.json이 없습니다 | 0_make_sample.py 또는 1_save_intrinsics.py를 실행한다 |
| T_base_cam.json이 없습니다 | 연습이면 `python 0_make_sample.py`를 실행한다. 실습실이면 `eye_in_hand.json`을 `code/D6`에 두고 `python 1_save_home.py real`로 만든다(고정 카메라면 D9 앱 「카메라 보정」 탭으로 만든다) |
| T_base_cam.json은 손목 카메라로 만든 파일인데 code/D6에 eye_in_hand.json이 없습니다 | 홈 포즈만 바뀌고 옛 행렬이 남는 것을 막으려고 멈춘 것이다. `eye_in_hand.json`을 `code/D6`에 두고 `python 1_save_home.py real`을 다시 실행한다. 카메라를 고정했으면 `T_base_cam.json`을 지우고 카메라 보정으로 새로 만든다 |
| 끝단이 수직에서 … 기울어 있습니다 | 손목 카메라의 홈 포즈는 끝단이 수직이어야 한다(2° 안). 강사가 펜던트로 자세를 rx 180, ry 0으로 맞춘 뒤 다시 실행한다 |
| T_base_cam의 이동 성분이 모두 10보다 작습니다 | T_base_cam.json이 m 단위이거나 손으로 고친 파일이다. `python 1_save_home.py real`을 다시 실행한다(고정 카메라면 카메라 보정을 다시 해 저장한다) |
| T_base_cam의 방향 R(왼쪽 위 3×3)이 회전 행렬이 아닙니다 | 손으로 고친 파일이다. `python 1_save_home.py real`을 다시 실행한다(고정 카메라면 카메라 보정을 다시 해 저장한다) |
| robot.json의 …가 비어 있거나 숫자가 아닙니다 | `code/D6`에서 `python 1_save_home.py real`을 다시 실행한다. 「작업 범위를 정하지 못했습니다」가 나오면 그 줄의 안내대로 준비한다(실습 1 순서 4) |
| base_target.json을 연습 파일로 계산했습니다 | 실습실 intrinsics.json과 실습 1에서 만든 T_base_cam.json으로 2_to_base.py를 다시 실행한다 |
| 안전 검사: … 작업 범위 … 밖입니다 | 물체를 작업 범위 안쪽으로 옮긴다 |
| 안전 검사: 비상정지가 눌려 있습니다 | 주변을 확인하고 강사와 함께 비상정지를 푼다 |
| robot.json이 연습 파일입니다 | `code/D6`에서 `python 1_save_home.py real`을 실행해 실습실 파일로 바꾼다(실습 1 순서 4) |
| robot.json에 홈 포즈가 없습니다 | 실습 1의 `python 1_save_home.py`(실습실이면 `real`)로 홈 포즈를 저장한다 |
| 로봇이 홈 포즈가 아니었습니다 | 로봇을 홈 포즈로 돌려놓았다. D5 촬영부터 다시 한다 |
| 끝단 Z …가 최저 허용 높이보다 낮아 홈으로 가지 않습니다 | 강사가 펜던트로 끝단을 올린다 |
| 펜던트에서 브리지 스크립트를 실행하세요 / 브리지 스크립트가 접속하지 않았습니다 | 강사가 펜던트에 넣어 둔 스크립트를 실행한다. 스크립트의 PC_IP가 이 PC인지 확인한다 |
| 로봇 연결 실패: …가 응답하지 않습니다 / 연결을 거부했습니다 | robot.json의 ip가 맞는지, 이 PC가 로봇과 같은 네트워크에 연결돼 있는지 강사에게 확인한다 |
| 이 PC의 포트 12345를 쓸 수 없습니다 | 앞서 실행한 python 창(3_move_above.py 등)을 닫고 다시 실행한다 |
| 모드는 소문자 real만 쓴다 | `3_move_above.py`에 `real`, `repeat`, `low`, `offset` 말고 다른 인자를 줬거나 `repeat`, `low`, `offset`을 둘 이상 붙였다. 연습은 인자 없이, 실습실은 `real`(소문자) 뒤에 이동 종류 하나만 붙인다 |
| offset.json이 없습니다 / offset.json이 연습 값입니다 | 실습 5의 `python 5_make_offset.py`를 실행한다. 연습 값(`sample`)으로 만든 offset.json은 실습실 로봇에 쓸 수 없으니 실습 4의 5회를 마친 뒤 인자 없이 다시 실행한다 |
| 실습 4의 5회 이동(move_log.csv …)과 submit.py의 … 5개씩이 먼저 필요합니다 | 5회 측정 이동(`real`만, 종류 없이)을 5번 하고 `submit.py`의 ERROR_DX_MM, ERROR_DY_MM(그리고 `6_error_map.py`는 HEIGHT_RULER_MM)를 숫자 5개씩 채운다. 연습은 `sample`을 붙인다 |
| 4_fault_inject.py에서 NameError: name '____' | 빈칸 두 곳(fx를 10% 크게 넣는 줄, X, Y 거리 줄)을 채우지 않았다. `2_to_base.py`의 빈칸 1, 2도 채워져 있어야 한다 |
| 5_make_offset.py, 6_error_map.py에서 NameError: name '____' | 각 파일의 빈칸 1곳(보정값 줄, 기울기 줄)을 채운다 |
| 터미널이 code/D6 폴더가 아닙니다 | `submit.py`, `5_make_offset.py`, `6_error_map.py` 중 하나를 다른 폴더에서 실행했다. `cd code/D6` 다음에 다시 실행한다 |

## 마무리

오늘은 target.json의 픽셀과 depth를 카메라 좌표로, 다시 T_base_cam으로 로봇 베이스 좌표로 바꿔 base_target.json을 만들었다. T_base_cam은 홈 포즈와 손-눈 보정 결과(`eye_in_hand.json`)로 `1_save_home.py real`이 만든 파일을 썼다. 연습 로봇으로 안전 검사를 확인한 뒤 실습실 로봇을 물체 위 띄우는 높이로 보내 5회 오차를 쟀고, 이동이 끝날 때마다 홈 포즈로 돌아왔다. D7부터는 조 파일 3개(intrinsics.json, T_base_cam.json, robot.json)와 robot_io.py를 그대로 쓰고, `offset.json`을 목표에 더해 경로를 만든다. 틀린 값을 일부러 넣어 보는 `4_fault_inject.py`로 어떤 오차를 코드 검사가 잡고 어떤 오차를 자로 재야만 아는지 확인했고, `6_error_map.py`와 같은 자리 반복, 높이 50 mm 이동으로 오차가 자리, 로봇 반복, 높이 중 어디에서 오는지 갈랐다. `captures/mm_error.json`은 D2 → D5 → D6 → D7 → D9의 mm 오차 사슬의 D6 칸이다. `python submit.py`의 마지막 줄이 「모두 통과」면 오늘 제출이 끝난다.
