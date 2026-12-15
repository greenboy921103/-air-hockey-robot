# 1:1 에어하키 대전 로봇

혼자 온 사람도 대전할 수 있도록 맞은편에서 퍽을 받아치는 평면 2축 패들 로봇을 설계한다. 사람은 마우스로 자기 패들을 조작하고, 로봇은 상단·사선 카메라 영상과 두 축의 측정값으로 움직인다. 목표는 사람이 먼저 서브하고 한쪽이 3점을 얻을 때까지 진행하는 경기다.

**새싹 로봇 운용 SW · 김용현 · 교안 1~7일차 설계 및 부분 검증**

[산출물 전체 목록](docs/register.md) · [요구사항별 시험 결과](docs/tests.md) · [실행 환경과 재현 방법](docs/env.md)

![MuJoCo 모델 v2의 로봇 진영과 2축 갠트리](docs/images/gantry-v2.png)

## 일차별 제출 자료

| 일차 | 설계 질문 | 자료 |
|---|---|---|
| 1 | 무엇을 어디까지 만들 것인가? | [차터](docs/charter.md) · [산출물 목록](docs/register.md) |
| 2 | 혼자 왔을 때 어떤 역할이 비어 있는가? | [문제 정의](docs/problem.md) |
| 3 | 언제 득점하고 언제 종료하는가? | [요구사항](docs/requirements.md) · [판정](src/judge.py) · [시험](tests/test_judge.py) |
| 4 | 경기장과 로봇은 어떤 정보를 주고받는가? | [구조·안전](docs/architecture.md) · [장면](docs/scene.md) · [v0](scenes/air_hockey.xml) |
| 5 | 왜 두 축이 필요한가? | [기능](docs/functions.md) · [개념](docs/concept.md) · [환경](docs/env.md) |
| 6 | 패들이 퍽 뒤에 닿을 수 있는가? | [기구](docs/mechanism.md) · [v1](models/air_hockey_v1.xml) · [그림](docs/images/reach-v1.png) |
| 7 | 얼마나 큰 힘이 필요하고, 퍽을 계속 볼 수 있는가? | [구동·전기](docs/drive.md) · [센서와 결과](docs/sensors.md) · [부품 목록](docs/bom.md) · [v2](models/air_hockey_v2.xml) |

## 7일차 센서 비교와 최종 모델

[센서 비교 시험](docs/sensor-comparison.md) · [두 카메라 모델](models/air_hockey_v2_dual.xml) · [11개 구성 비교표](results/sensors/comparison.csv) · [선정 모델 재검사](scripts/check_selected.py)

가로대가 움직이는 세 장면에서 상단 단독은 퍽을 145/169장, 보정한 두 카메라는 169/169장에서 찾았다. 다음 설계에는 상단·사선 각 1대(640 × 360, 60 fps)와 축 센서 2개를 사용한다. 상단 한 대 모델은 비교와 재현용으로 보존한다.

## 확인한 범위

- 점수판과 오른쪽 골라인 판정 단위 시험 8건을 통과했다. 정지 퍽 세 위치에서 각 1회 반구했고, 직선으로 접근하는 퍽과 로봇 서브도 중앙선을 넘었다.
- 상단 단독에서 입력을 끊은 시험에서는 수비로 전환한 뒤 다시 추적했다. 패들은 퍽에 닿았지만 1.5초 내에 상대 진영으로 보내지 못했다. [8개 장면 결과](results/gantry/summary.csv)에서 접촉과 통과 시각을 따로 확인할 수 있다.
- 두 카메라 중 상단만 200 ms 끊으면 반구했고, 두 입력을 함께 끊으면 실패했다. 선정 구성의 직선 9회는 모두 반구했다.
- 사람의 마우스 조작, 양쪽 골문 감지, 자동 회수와 경기 완주는 후속 구현·통합 검증 항목이다. [작업 계획](docs/plan.md)은 교안 9일차까지 설계를 우선한다.
