# 1:1 에어하키 대전 로봇 개발 환경 명세

D11 · 03 설계 · v0.4 · 2026-12-15 · 작성 김용현

## 교안의 공통 환경 예시

| 항목 | 5일차 교안 기준 |
|---|---|
| 운영 체제 | Windows (강의실 PC) |
| 파이썬 환경 | uv, 강의 예제 vol3와 같은 pyproject |
| 시뮬레이터 | MuJoCo 3.17.0, ROS 미사용 |
| 주요 라이브러리 | numpy 2.5.4, matplotlib 3.11.2, scipy 1.18.1 |
| 모델 파일 | MJCF (MuJoCo 3.17 문법) |
| 코드 작성 | 과정에서 정한 AI 코딩 에이전트 |
| 저장소 | GitHub, 프로젝트당 한 개 |

## 프로젝트 실행 기록

Windows 가상환경에서 Python 3.12.14와 pytest 9.1.1로 경기 판정 테스트 5건을 통과했다. MuJoCo 뷰어에서 경기장 장면을 열어 확인했다. 5일차 교안 22쪽은 환경 표의 숫자를 설명용 예시로 표시한다. 표의 버전과 실제 실행 기록을 분리한다.

2026-12-07 6일차 로컬 검증에서는 Windows 프로젝트 가상환경(`agentic_SW\.venv`)의 MuJoCo 4.0.1로 `models/air_hockey_v1.xml`을 뷰어에서 열고 `scripts/check_reach.py`를 실행했다.

## 7일차 실행과 확인

독립 Linux 환경에서 Python 3.12.16, MuJoCo 4.0.1 및 3.17.0, NumPy 2.5.5, OpenCV 5.1.0으로 동일한 8개 장면을 실행했다. EGL로 화면 밖에서 렌더링했다. 두 MuJoCo 버전을 Linux에서 비교했을 때 타격 성공 여부와 첫 접촉·중앙선 통과 시각이 일치했다. 일부 픽셀 오차와 명령값은 다르다.

압축의 폴더 구조를 유지한다. PowerShell에서 Airhockey 폴더를 작업 경로로 쓰고 상위에 기존 가상환경이 있는 경우 아래 명령을 사용한다. 별도 폴더에서 실행하면 파이썬 경로만 맞춘다.

```powershell
& "..\.venv\Scripts\python.exe" -c "import sys, mujoco, numpy, cv2; print(sys.executable, mujoco.__version__, numpy.__version__, cv2.__version__)"
& "..\.venv\Scripts\python.exe" -m pytest -q tests/test_judge.py
& "..\.venv\Scripts\python.exe" scripts/check_reach.py
& "..\.venv\Scripts\python.exe" scripts/check_gantry.py
```

cv2가 없으면 같은 가상환경에 opencv-python 패키지가 필요하다. 판정 검사는 pytest, 도달성 검사는 Matplotlib도 필요하다. 도달성 검사는 reach-v1.png를 다시 쓴다. 마지막 명령은 별도 창을 열지 않고 docs/images의 v2 PNG 네 장과 results/gantry의 frames.csv, summary.csv를 갱신한다. 원본 측정값을 보존하려면 압축을 새 폴더에 풀어 실행한다. initial-light.csv는 직접광 반사를 조정하기 전 기록이며 mujoco-3.17.0.csv는 버전 비교용이다.

[시험 결과 해석](sensors.md) · [기구 확인](scene.md)

## 재현 시 대조할 값

| 검사 | 확인할 항목 |
|---|---|
| 판정 | 8건 통과. 3일차에 실행했던 5건이 포함된다. |
| 정적 도달성 | 첫 서브 간격 15.0 mm, P1~P4 부족 거리 0·0·0·30 mm |
| 갠트리 | 8개 장면, 기본 3개 위치에서 접촉 뒤 중앙선 통과, outage에서 예측·수비·재추적. 상세 시간은 [기록](../results/gantry/summary.csv) 참조 |

독립 실행에서는 OpenCV의 headless 패키지를 사용했다. 영상 표시 창은 필요하지 않지만 MuJoCo 렌더링을 위한 그래픽 환경은 필요하다. 판정, 도달성, 갠트리 검사는 모두 저장소 루트에서 실행한다. 패키지가 설치된 다른 가상환경에서는 위 실행 파일 경로를 그 환경의 Python으로 바꾼다.

조명 비교는 별도 사본의 [v2 모델](../models/air_hockey_v2.xml)에서 light의 `specular="0 0 0"` 속성만 제거하고 같은 검사를 실행한다. 기본 조명 결과는 [초기 기록](../results/gantry/initial-light.csv)과 대조한다. 별도 사본에서 시험해야 최종 설정의 기록과 혼동하지 않는다.

## 센서 비교 최종본 재현

**빠른 검산**은 첫 번째 명령으로 가능하다. 표준 라이브러리만 사용해 동봉된 프레임 기록과 집계, 공통 시각의 위치, 명령 상한과 두 버전의 사건 결과를 대조한다. 두 번째 명령은 현재 환경에서 선정 모델의 8개 장면을 렌더링한다.

```powershell
& "..\.venv\Scripts\python.exe" scripts/verify_sensors.py
& "..\.venv\Scripts\python.exe" scripts/check_selected.py
```

아래 순서로 4.0.1에서 전체 비교를 다시 실행할 수 있다. 복사본에서 실행한다. 로그와 이미지를 다시 쓰며 화면을 띄우지 않는다. 그래픽 장치에 따라 수 분 이상 걸릴 수 있다.

```powershell
& "..\.venv\Scripts\python.exe" scripts/compare_sensors.py
& "..\.venv\Scripts\python.exe" scripts/check_range.py
& "..\.venv\Scripts\python.exe" scripts/range_control.py
& "..\.venv\Scripts\python.exe" scripts/check_views.py
& "..\.venv\Scripts\python.exe" scripts/check_filter.py
& "..\.venv\Scripts\python.exe" scripts/check_selected.py
& "..\.venv\Scripts\python.exe" scripts/verify_sensors.py
```

- [카메라 비교](../scripts/compare_sensors.py)는 8가지 구성의 시험을 진행한다. 한 가지만 재실행하려면 파일명 뒤에 `tuned60` 등 구성 이름을 붙인다. 비교용 코드에서는 v2 원문에 사선 카메라를 삽입하고, 선정 확인에서는 [두 카메라 XML](../models/air_hockey_v2_dual.xml)을 읽는다. [추가 위치 검사](../scripts/check_views.py)가 두 모델의 카메라 자세·화각과 기구 값을 대조한다.
- [광선 가시성](../scripts/check_range.py)은 top60 기록을 재생한다. [거리 센서 제어](../scripts/range_control.py)는 거리만으로 퍽 위치를 추정해 3가지 구성으로 패들을 움직인다. [검출 필터 실험](../scripts/check_filter.py)은 세 해상도의 동일 영상에서 후보 조건을 바꿔 본다.
- 결과는 [비교표](../results/sensors/comparison.csv)와 같은 폴더에 저장한다. 구성명.csv는 장면별 요약이고 구성명-frames.csv는 프레임별 기록이다. 거리 센서 3개는 range-control 파일에 함께 저장한다. 거리 센서에서는 공통 열 이름 rgb_x_mm·rgb_y_mm에 거리 기반 위치가 기록되고 width와 cameras는 0이다.
- [선정 모델 검사](../scripts/check_selected.py)는 실행한 버전별로 selected-버전.csv와 프레임 기록을 만든다. 3.17.0의 독립 환경에서 같은 스크립트를 돌려 교차 확인했다. 두 버전 결과를 동봉하므로 기록 검산에 두 버전을 모두 설치할 필요는 없다.
- 비교표의 sweep_used는 세 가림 장면에서 검출기가 반환한 위치 수이며 sweep_in20은 그중 오차 20 mm 이내인 수다. sweep_gap_in20_ms는 오차 초과까지 포함한 최장 공백이다. [검산](../scripts/verify_sensors.py)은 제출본에서 확인한 성공과 실패의 재현을 점검한다. 검출기나 물리 설정을 바꾸면 달라진 결과와 원인을 따로 기록한다.

[산출물 목록으로 돌아가기](register.md)
