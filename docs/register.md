# 1:1 에어하키 대전 로봇 산출물 목록

개인 프로젝트 · 김용현 · v0.9 · 2026-12-18 · 1~8일차

**작성**은 해당 설계 문서와 근거가 준비된 상태다. 강사 승인이나 기능 전체의 시험 통과 여부는 별도로 판단한다. 요구사항별 결과는 [D04](tests.md)에 기록한다.

| ID | 산출물 | 단계 | 파일 | 작성 책임자 | 검토 담당 | 상태 | 문서 버전 | 관련 요구사항 |
|---|---|---|---|---|---|---|---|---|
| D01 | 문제 정의서 | 01 문제 발굴 | [problem.md](problem.md) | 김용현 | 김용현 | 작성 | v2.2 | R-01·R-05·R-09 |
| D02 | 프로젝트 차터 | 01 문제 발굴 | [charter.md](charter.md) | 김용현 | 김용현 | 작성 | v1.4 | R-01~R-10 |
| D03 | 요구사항 명세 | 02 요구사항 | [requirements.md](requirements.md) | 김용현 | 김용현 | 작성 | v0.7 | R-01~R-10 |
| D04 | 요구사항 추적표·시험 시나리오 | 02 요구사항 | [tests.md](tests.md) | 김용현 | 김용현 | 작성 | v1.3 | R-01~R-10 |
| D05 | 작업 계획·일정·위험 목록 | 02 요구사항 | [plan.md](plan.md) | 김용현 | 김용현 | 작성 | v1.3 | 공통 |
| D06 | 시스템 구조·인터페이스 | 03 설계 | [architecture.md](architecture.md) | 김용현 | 김용현 | 작성 | v0.6 | R-01~R-10 |
| D07 | 장면 구성표 | 03 설계 | [scene.md](scene.md) | 김용현 | 김용현 | 작성 | v0.6 | R-01~R-07 |
| D08 | 안전 개념 | 03 설계 | [architecture.md 안전 절](architecture.md#안전-고려사항) | 김용현 | 김용현 | 작성 | v0.6 | R-03·R-07~R-09 |
| D09 | 기능 분해 | 03 설계 | [functions.md](functions.md) | 김용현 | 김용현 | 작성 | v0.9 | R-01~R-10 |
| D10 | 개념 설계 | 03 설계 | [concept.md](concept.md) | 김용현 | 김용현 | 작성 | v0.6 | R-03~R-05·R-09 |
| D11 | 개발 환경 명세 | 03 설계 | [env.md](env.md) | 김용현 | 김용현 | 작성 | v0.4 | 공통 |
| D12 | 기구 설계와 도달성 | 03 설계 | [mechanism.md](mechanism.md) | 김용현 | 김용현 | 작성 | v0.4 | R-03~R-05·R-07 |
| D13 | 구동·전기 설계 | 03 설계 | [drive.md](drive.md) | 김용현 | 김용현 | 작성 | v0.3 | R-03~R-05 |
| D14 | 센서 설계와 관측 시험 | 03 설계 | [sensors.md](sensors.md) · [비교 부록](sensor-comparison.md) | 김용현 | 김용현 | 작성 | v0.4 | R-01~R-10 |
| D15 | 부품 목록 | 03 설계 | [bom.md](bom.md) | 김용현 | 김용현 | 작성 | v0.3 | R-02~R-07 |
| D16 | 동작 설계서 | 03 설계 | [behavior.md](behavior.md) · [상태도](behavior.png) | 김용현 | 김용현 | 작성 | v1.1 | R-01~R-10 |
| D17 | 위험성 평가서 | 03 설계 | [risk.md](risk.md) | 김용현 | 김용현 | 작성 | v1.1 | R-03~R-09 |

## 실행 자료와 시험 근거

| 교안 | 모델·코드 | 그림·기록 |
|---|---|---|
| 3일차 | [점수판과 골 판정](../src/judge.py) · [단위 시험](../tests/test_judge.py) | [시험 케이스와 실행 이력](requirements.md) |
| 4일차 | [기본 장면 v0](../scenes/air_hockey.xml) | [뷰어 화면](images/scene-v0.png) |
| 6일차 | [기구 v1](../models/air_hockey_v1.xml) · [도달성 검사](../scripts/check_reach.py) | [작업공간 그림](images/reach-v1.png) |
| 7일차 | [갠트리 v2](../models/air_hockey_v2.xml) · [센서·구동 검사](../scripts/check_gantry.py) | [갠트리](images/gantry-v2.png) · [상단 시야](images/top-v2.png) · [가림](images/blind-v2.png) · [반구](images/pass-v2.png) |
| 7일차 비교 | [프레임 기록](../results/gantry/frames.csv) · [초기 조명](../results/gantry/initial-light.csv) | [4.0.1](../results/gantry/summary.csv) · [3.17.0](../results/gantry/mujoco-3.17.0.csv) |
| 7일차 센서 선정 | [선정 모델](../models/air_hockey_v2_dual.xml) · [카메라 비교](../scripts/compare_sensors.py) · [선정 확인](../scripts/check_selected.py) | [비교표](../results/sensors/comparison.csv) · [4.0.1](../results/sensors/selected-4.0.1.csv) · [3.17.0](../results/sensors/selected-3.17.0.csv) |
| 7일차 추가 검증 | [광선](../scripts/check_range.py) · [거리 추정](../scripts/range_control.py) · [시야](../scripts/check_views.py) · [필터](../scripts/check_filter.py) · [검산](../scripts/verify_sensors.py) | [광선 결과](../results/sensors/rays.csv) · [추가 위치](../results/sensors/holdout.csv) · [필터 결과](../results/sensors/fill-test.csv) |
| 8일차 수비 비교 | [비교 코드](../scripts/check_recovery.py) · [검증 계획](plan.md) | [기존 25조건](evidence/recovery.csv) · [정지 변위 재분석](evidence/stationary.csv) |
| 8일차 근거 자료 | [개발 기록](dev_log.md) · [실험과 결정 E01~E10](experiments.md) | [실제 저장 화면](captures.md) · [원본 대조표](evidence/captures.csv) · [선행연구](literature.md) |

## 8일차 예방 설계

[위험성 평가](risk.md)에서 기존 기록 4건과 예비 평가 6건을 구분한다. [시험 계획 V01~V07](tests.md#예비-위험의-검증-계획)과 [대응 순서](architecture.md#구동-전에-확인할-조건), [변경 이유](dev_log.md)를 함께 확인한다. 예비 등급은 실험 결과에 따라 달라질 수 있다.

## 관리 기준

- 1~3일차의 목표·문제·판정에서 4~8일차 설계와 시험으로 이어진다. D04와 D05는 7일차 종합 검토에서 추가한 기준 문서다.
- D06과 D08은 같은 파일에서 함께 개정한다. 교안 일차와 산출물 번호는 서로 다르다.
- 김용현이 설계 선택과 검토를 담당하고 AI는 초안 작성과 검증을 보조한다. 내용 변경 시 해당 행의 버전·상태·링크를 갱신한다.
