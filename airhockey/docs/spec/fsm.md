# 상태 전이 · fsm.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 26 전이 | `Referee.apply(event)` | 사건 코드 → 상태 갱신·전이 ID 또는 None | D16, S-01～42 |

## 규칙

허용된 사건마다 설계의 전이 번호와 도착 상태를 반환한다. 정지 우선, 비허용 사건은 무변화다.

대표 시험은 [test_rule](../../tests/fsm/test_transitions.py)의 23행에서 시작한다.

## 설정값

transitions.json은 독립 검산표. 실행 규칙은 FLOW

## 하지 않는 것

장치 구동 및 점수 변경을 직접 수행하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/decision/fsm.py) 기준이다.

- `Referee.apply` 64～69행
- `Referee.dispatch` 71～85행
