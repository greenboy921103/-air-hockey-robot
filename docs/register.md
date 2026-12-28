# 산출물 목록과 개정 이력

새싹 · 1:1 에어하키 게임로봇 / 9일차 / D01～D17 · 9일차 반영 · v1.1 / 2026-12-28

설계 책임 김용현 · AI 작성 및 대조 지원 · 9일차 재검증 개정본

[구조서](software.md) · [시험 목록](tests.md) · [상세 계획](wbs.md) · [재검증 보고서](evidence/day09/report.md)

[9일차 초판](https://github.com/greenboy921103/-air-hockey-robot/tree/7540751bcbd3ff676f65a67440f323f0be2ce22a/docs)은 GitHub에 반영됐다. 아래에서 원본은 v1.2, 수정본은 별도 실행본 v1.2-day09를 가리킨다.

## 1. 이번에 바뀐 문서

| 기존 ID | 9일차 파일 | 이전 판 → 이번 판 | 변경 범위 |
| --- | --- | --- | --- |
| D06 · D08 연계 | [software.md](software.md) | v1.0 → v1.1 | 새 물리 모델의 흐름, 실제 함수 37개, 인터페이스·단위·안전 경계. 과거 구조서 원본은 별도 유지 |
| D04 | [tests.md](tests.md) | v2.0 → v2.1 | 5수준 시험 목록, 요구사항 10개, 전이 42행과 조건별 관측, 위험 시험 7개 |
| D05 | [wbs.md](wbs.md) | v1.4 → v1.5 | 상세 작업·담당·일차·결과물·기준 판과 변경 절차. 기존 계획서 보존 |
| 관리 문서 | register.md | v1.0 → v1.1 | 8일차 목록을 유지하고 신규 실행본과 9일차 개정 관계 추가 |

**재검증 개정**　2026-12-28. 초판 7540751을 보존한다. D06에 메뉴·접촉·상태 유효성 검사, D04에 재실행 결과와 조건별 호출, D05에 완료 범위와 후속 조치를 추가했다. 부록은 동일한 9일차 제출물의 시험 근거다. 신규 일차로 계산하지 않는다.

**초판 기록**　2026-12-28. 새 물리 환경과 8일차 이후 합의를 반영하기 위해 AI가 실제 코드와 기존 증거를 대조해 작성했다. 9일차 교안 6～10쪽, 13～18쪽, 22～23쪽을 기준으로 했다. 기존 미승인 초안은 채택하지 않았다. v1.2 개발 중 이미 구현된 기능은 사후 대조로 표시한다. 검토·제출·원격 반영 여부는 문서 작성과 구분한다.

## 2. 기존 제출본의 고정 이력

아래 표는 [GitHub의 1～8일차 목록](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/register.md)과 같은 시점의 기록이다. 링크는 당시 커밋에 고정했다. 표의 ‘작성’과 판 번호는 그 시점 기준이다. 현재 개정 파일은 위의 1절에서 연다.

`3e2ea075c5abbc297cbb9ba4480b0227faade18b`

| ID | 산출물 | 단계 | 파일 | 작성 책임자 | 검토 담당 | 상태 | 문서 버전 | 관련 요구사항 |
|---|---|---|---|---|---|---|---|---|
| D01 | 문제 정의서 | 01 문제 발굴 | [problem.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/problem.md) | 김용현 | 김용현 | 작성 | v2.2 | R-01·R-05·R-09 |
| D02 | 프로젝트 차터 | 01 문제 발굴 | [charter.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/charter.md) | 김용현 | 김용현 | 작성 | v1.4 | R-01～R-10 |
| D03 | 요구사항 명세 | 02 요구사항 | [requirements.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/requirements.md) | 김용현 | 김용현 | 작성 | v0.7 | R-01～R-10 |
| D04 | 요구사항 추적표·시험 시나리오 | 02 요구사항 | [tests.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/tests.md) | 김용현 | 김용현 | 작성 | v1.3 | R-01～R-10 |
| D05 | 작업 계획·일정·위험 목록 | 02 요구사항 | [plan.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/plan.md) | 김용현 | 김용현 | 작성 | v1.3 | 공통 |
| D06 | 시스템 구조·인터페이스 | 03 설계 | [architecture.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/architecture.md) | 김용현 | 김용현 | 작성 | v0.6 | R-01～R-10 |
| D07 | 장면 구성표 | 03 설계 | [scene.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/scene.md) | 김용현 | 김용현 | 작성 | v0.6 | R-01～R-07 |
| D08 | 안전 개념 | 03 설계 | [architecture.md 안전 절](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/architecture.md#안전-고려사항) | 김용현 | 김용현 | 작성 | v0.6 | R-03·R-07～R-09 |
| D09 | 기능 분해 | 03 설계 | [functions.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/functions.md) | 김용현 | 김용현 | 작성 | v0.9 | R-01～R-10 |
| D10 | 개념 설계 | 03 설계 | [concept.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/concept.md) | 김용현 | 김용현 | 작성 | v0.6 | R-03～R-05·R-09 |
| D11 | 개발 환경 명세 | 03 설계 | [env.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/env.md) | 김용현 | 김용현 | 작성 | v0.4 | 공통 |
| D12 | 기구 설계와 도달성 | 03 설계 | [mechanism.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/mechanism.md) | 김용현 | 김용현 | 작성 | v0.4 | R-03～R-05·R-07 |
| D13 | 구동·전기 설계 | 03 설계 | [drive.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/drive.md) | 김용현 | 김용현 | 작성 | v0.3 | R-03～R-05 |
| D14 | 센서 설계와 관측 시험 | 03 설계 | [sensors.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/sensors.md) · [비교 부록](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/sensor-comparison.md) | 김용현 | 김용현 | 작성 | v0.4 | R-01～R-10 |
| D15 | 부품 목록 | 03 설계 | [bom.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/bom.md) | 김용현 | 김용현 | 작성 | v0.3 | R-02～R-07 |
| D16 | 동작 설계서 | 03 설계 | [behavior.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/behavior.md) · [상태도](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/behavior.png) | 김용현 | 김용현 | 작성 | v1.1 | R-01～R-10 |
| D17 | 위험성 평가서 | 03 설계 | [risk.md](https://github.com/greenboy921103/-air-hockey-robot/blob/3e2ea075c5abbc297cbb9ba4480b0227faade18b/docs/risk.md) | 김용현 | 김용현 | 작성 | v1.1 | R-03～R-09 |

## 3. 신규 실행본과 연결할 증거

아래 경로는 별도 실행본 airhockey-v1.2.zip의 AirHockey 폴더 기준이다. GitHub용 ZIP에는 네 문서와 evidence/day09 하위의 근거를 담았다. 실행본과 대용량 로그는 따로 배포한다.

| 분류 | 파일 또는 폴더 | 적용 상태 |
| --- | --- | --- |
| 설계 합의 | airhockey-design-baseline.md · docs/airhockey-predesign-20261224.md | K01～09와 갱신된 K06을 기준으로 사용. 임시값은 유지하되 확정 보류 |
| 모델 | src/model.py · src/court.py · models/release/ · config/transitions.json | 장면 네 종류와 전이 원본. XML만으로 전체 게임을 실행할 수 없음 |
| 10일차 관련 | docs/structure.md · docs/spec/ · docs/dev_log.md · src/ · tests/ | 실제 구현과 사후 명세 포함. 교안 기준 검토 예정 |
| 11일차 관련 | docs/integration.md · docs/demo.md · evidence/final/verified/1 및 3 | 이전 자동 경기 시연과 별도 airhockey-play.mp4. 최신 실행본의 실제 사용자 증거와 구분 |
| 평가·결함 | results.csv · docs/defects.md · evidence/final/ | 기존 자동 경기 30행, 형상·속도·재시험 기록. 평가 단위 확인 필요 |
| v1.1 회수 | docs/recovery-plus.md · evidence/recovery_plus/ | 미득점 정체 복구와 자동 72경기. 두 멈춤 신고 원인은 미확정 |
| v1.2 비교 | docs/paired.md · evidence/paired/ · airhockey-comparison.html | 576시도, 64개 첫 귀환, 8개 궤적과 처리 함수 기록. 표본 중복 주의 |
| 인수·운영 | README.md · docs/acceptance.md · review.py · archive.py · collect_games.py | 실제 경기 자료와 체감 검토 전. 수동 개입 분리 |
| 별도 문서 | airhockey-history.pdf · airhockey-guide.pdf · airhockey-introduction.pdf | 개발 이력·사용법·프로젝트 소개용. 9일차 제출 파일과 분리 |

## 4. 보존 원칙

기존 GitHub 제출본과 실행본의 원자료를 그대로 보관한다. 네 문서와 evidence/day09 폴더의 상대 위치를 유지한다. GitHub 원본을 볼 때는 인터넷과 저장소 읽기 권한이 필요하다. 이후 제출 시 변경한 판과 실제 반영 커밋을 기록한다.
