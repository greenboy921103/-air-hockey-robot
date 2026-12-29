# 축별 제동 · axis.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 23 축 명령 | `axis(p, v, u, target, lo, hi, cap, acc, dt, gain=18)` | 실제 위치·목표·한계(m), 속도·직전 명령·상한(m/s), 가속도(m/s²), 간격(s), 이득(1/s) → 희망·명령 속도(m/s), 제동 여유(m) | D13, K05 |

## 규칙

제동 여유가 부족하면 희망 속도를 0으로 낮춘다. 한 스텝 명령 변화량은 가속도 한도와 시간 간격의 곱 이하다.

대표 시험은 [test_reverse_slew](../../tests/unit/test_contracts.py)의 60행에서 시작한다.

## 설정값

robot.brake_ratio, robot.margin_m 및 축별 입력

## 하지 않는 것

희망 속도를 실제 위치로 기록하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/control/axis.py) 기준이다.

- `axis` 17～28행
