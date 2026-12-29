# 사건 대조 · incident.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 27 사건 대조 | `reconcile(a, e)` | 랠리와 사건 증거·시각(s) → 처리 여부(bool)·판정 갱신 | D16·17, E06 |

## 규칙

상충하는 골 증거는 점수 확정 전에 보류한다. 같은 랠리의 기록만 대조한다.

대표 시험은 [test_delayed](../../tests/integration/test_full.py)의 83행에서 시작한다.

## 설정값

랠리 번호, 판정 시각과 골선 증거

## 하지 않는 것

충돌 증거를 지우고 새 경기를 만들지 않는다.

지연 확정은 최초 1회만 reviewed를 기록한다. 사건 발생과 확인 시각을 분리한다. [재검토 시험](../../tests/integration/test_goal_log.py) 참조.

## 구현 대조

[구현 파일](../../src/airhockey/safety/incident.py) 기준이다.

- `reconcile` 22～123행
