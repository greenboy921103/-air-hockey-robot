# 경기 기록 · trace.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 34 기록 | `Log.snapshot()` | 현재 경기 객체 → 시계열 버퍼 저장, 사건·신호·전이와 결과 파일 갱신 | D04, E03·08 |

## 규칙

동일 경기의 상태·신호·사건·요약을 같은 출력 폴더에 남긴다.

대표 시험은 [test_single_game](../../tests/system/test_one.py)의 6행에서 시작한다.

## 설정값

실행 시 선택한 기록 폴더

## 하지 않는 것

기록 동작으로 경기 상태를 되돌리지 않는다.

## 보완 규칙 · I-03과 I-05

일반 득점은 certified, 양쪽 신호 충돌은 conflict, 보류 후 인정된 득점은 reviewed로 기록한다. 충돌만으로 점수를 바꾸지 않는다. 신호 근거 시각 t와 기록 시각 recorded_at은 초 단위로 분리한다. 같은 득점을 다시 세거나 스냅숏을 저장할 때 행을 복제하지 않는다. [양측 및 지연 시험](../../tests/integration/test_goal_log.py)을 참조한다.

## 구현 대조

[구현 파일](../../src/airhockey/logging/trace.py) 기준이다.

- `Log.snapshot` 30～70행
- `Log.close` 23～28행
