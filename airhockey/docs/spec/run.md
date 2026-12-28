# 실행과 입력 · run.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 03 입력 | `Session.event(e)` | 키·마우스 이벤트 → 조작·일시정지·재개 상태 | R-01·02, D16 |
| 06 진행 | `Session.advance(steps)` | 물리 스텝 수(개) → 허용된 경기 진행 및 기록 | D06·16, E08 |

## 규칙

메뉴와 세션을 연결하고 클릭 대기·일시정지·안전 정지를 구분한다. 입력 허가 후 스텝을 진행한다.

대표 시험은 [test_menu_during_match](../../tests/integration/test_day09.py)의 183행에서 시작한다.

## 설정값

physics 기본값, 사용자 실행 인자

## 하지 않는 것

표시 전환으로 경기 점수와 물리 시각을 초기화하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/run.py) 기준이다.

- `Session.event` 286～389행
- `Session.advance` 403～446행
