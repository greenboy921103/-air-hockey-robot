# 1:1 에어하키 대전 로봇 개발 환경 명세

03 설계 · 김용현 · v0.1 · 2026-12-02

## 과정 지정 환경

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

Windows 가상환경에서 Python 3.12.14와 pytest 9.1.1로 경기 판정 테스트 5건을 통과했다. MuJoCo 뷰어에서 경기장 장면을 열어 확인했다. 위 표의 패키지 버전은 교안 지정값이며 각 설치 버전의 대조는 후속 확인 항목이다.

2026-12-07 6일차 로컬 검증에서는 Windows 프로젝트 가상환경(`agentic_SW\.venv`)의 MuJoCo 4.0.1로 `models/air_hockey_v1.xml`을 뷰어에서 열고 `scripts/check_reach.py`를 실행했다.
