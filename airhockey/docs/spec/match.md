# 경기 진행 · match.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 10 골문 | `Match.observe_goal()` | 입구 통과 이력·형상(m)·자세 → 판정 처리 및 증거 갱신 | R-06, E06 |
| 25 경기 감독 | `Match.manage()` | 경기 단계·센서·서브권 → 다음 기계 단계·구동 허가 또는 보류 | D16, K06 |
| 30 서브 준비 | `Match.serve_safe()` | 배치·퇴피·속도(m/s)·감지 → 준비 허용 여부(bool) | R-07, V04 |
| 31 비상 재배치 | `Match.manual_restart()` | 완전 이탈·경기 보류 상태 → 허용 시 해당 랠리 재배치와 수동 개입 기록 | K06, R-09 |

## 규칙

득점과 회수를 구분한다. 3점에 도달하면 승자를 고정하고 새 서브를 차단한다.

대표 시험은 [test_r08_mirror](../../tests/integration/test_day09.py)의 68행에서 시작한다.

## 설정값

physics와 형상은 Rally에서 전달, 구동 단계별 공차는 내부

## 하지 않는 것

퍽을 제자리로 순간이동시켜 자동완주로 처리하지 않는다.

## 추가 계측

Match.record_signal(kind, event_time, player_end, robot_end)은 확정 또는 충돌 시각과 양쪽 골문 상태를 받아 해당 랠리의 기록에 한 행을 남긴다. 점수판을 갱신하지 않는다. [득점별 로그 시험](../../tests/integration/test_goal_log.py)에서 검증한다.

## 구현 대조

[구현 파일](../../src/airhockey/decision/match.py) 기준이다.

- `Match.observe_goal` 57～70행
- `Match.manage` 269～396행
- `Match.serve_safe` 247～267행
- `Match.manual_restart` 87～127행
- `Match.record_signal` 38～44행
- `Match.goal_signals` 46～55행
