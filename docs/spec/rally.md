# 양측 패들 제어 · rally.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 05 사람 목표 | `Rally.aim(x, y)` | x·y(m) → 사람 진영 안의 목표(m) | K01·02, R-02·03 |
| 24 구동 | `Rally.motor()` | 명령·축 속도(m/s)·간격(s) → 모터 제어력(N)과 구동 기록 | D13, R-03 |

## 규칙

사람 목표·로봇 목표·명령을 구분하고 시간 간격과 축 상한을 적용한다.

대표 시험은 [test_mirror_and_boundary](../../tests/integration/test_integration.py)의 28행에서 시작한다.

## 설정값

robot, observation_hz, physics.step_s

## 하지 않는 것

단순 접촉 횟수를 반구 수로 사용하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/control/rally.py) 기준이다.

- `Rally.aim` 135～139행
- `Rally.motor` 223～356행
