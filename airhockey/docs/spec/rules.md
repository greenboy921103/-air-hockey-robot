# 정지와 재개 감독 · rules.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 07 감독 | `Supervision.step()` | 잠금·보호·축 상태와 실제 위치(m) → 진행 또는 정지 | D08·17, V01·02 |

## 규칙

유효하지 않은 피드백은 계산 전에 잠근다. 타격 중 미분리가 지속되면 관찰로 복귀하고 이력을 보존한다.

대표 시험은 [test_s15_attached](../../tests/integration/test_day09.py)의 118행에서 시작한다.

## 설정값

review.continuous_contact_s, 보호 입력

## 하지 않는 것

시간만으로 득점이나 추가 타격을 확정하지 않는다.

미분리 입력으로 S-15를 검사했다. 접근 불가, 임박, 기회 소진을 모두 실제 경기에서 관찰한 근거는 없다. V06의 축 시각 역행과 고정값은 별도 검증 대상이다.

## 구현 대조

[구현 파일](../../src/airhockey/safety/rules.py) 기준이다.

- `Supervision.step` 203～223행
- `finite_feedback` 7～9행
- `safe_axes` 12～29행
- `Supervision.review_contact` 118～132행
