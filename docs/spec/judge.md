# 득점과 서브 · judge.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 12 평면 기준 | `has_fully_crossed_goal_line(*, center_mm: float, radius_mm: float, goal_line_mm: float)` | 중심·반지름·골선(mm) → 완전 초과 여부(bool), 과거 평면 시험용 | D03, R-06 |
| 13 점수 | `Scoreboard.observe_goals(*, in_player_goal: bool, in_robot_goal: bool)` | 양측 유효 신호(bool) → 점수(점)·랠리 활성·다음 서브권 갱신 | K06, R-06～08 |
| 14 서브 | `Scoreboard.serve(side: str)` | 진영 코드 → 허용 여부(bool), 성공 시 랠리 활성 | R-01·07·08 |
| 15 정체 재개 | `Scoreboard.restart_stalled_rally(side: str)` | 정체 진영 → 재개 허용 여부(bool), 점수 유지 | K06, T23 |

## 규칙

후단이 정확히 골선에 닿으면 0점이다. 초과 후 한 번만 더한다. 승자 확정 뒤 서브를 금지한다.

대표 시험은 [test_same_goal_counts_once_across_two_frames](../../tests/unit/test_judge.py)의 18행에서 시작한다.

## 설정값

골선·반지름은 입력, 3점 선승은 고정 규칙

## 하지 않는 것

입구 통과 방향과 물리적 회수는 감독이 확인한다.

## 구현 대조

[구현 파일](../../src/airhockey/decision/judge.py) 기준이다.

- `has_fully_crossed_goal_line` 4～13행
- `Scoreboard.observe_goals` 23～41행
- `Scoreboard.serve` 55～62행
- `Scoreboard.restart_stalled_rally` 43～53행
