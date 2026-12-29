# 반구 동작 선택 · defense.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 17 대응 | `RecoveryGuard.update(t, obs, pad)` | 시각(s)·관측 위치 또는 누락·패들(m) → 의도·목표 갱신 | K05, R-04·05 |

## 규칙

관측이 끊긴 경우 진행 중인 타격을 그대로 강행하지 않는다. 저속 퍽에는 회수 경로를 선택할 수 있다.

대표 시험은 [test_loss_in_stroke](../../tests/integration/test_pace.py)의 79행에서 시작한다.

## 설정값

robot.max_x_mps, robot.ax_mps2 · 전환 임계값은 코드에 남음

## 하지 않는 것

모터에 힘을 직접 주지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/decision/defense.py) 기준이다.

- `RecoveryGuard.update` 210～319행
