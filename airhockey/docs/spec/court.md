# 형상과 여유 · court.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 20 목표 제한 | `project(shape, x, y, pad=0.041)` | 형상·목표·여유(m) → 제한된 좌표(m) | K05, R-03 |
| 21 외곽 | `clearance(shape, x, y, radius=0.035)` | 형상·중심·반지름(m) → 부호 있는 외곽 여유(m) | D12·17, V02 |
| 22 제동 | `stop_gap(shape, x, y, vx, vy, ax, ay)` | 형상·위치(m)·속도(m/s)·감속도(m/s²) → 예상 정지 여유(m) | K05, E03 |

## 규칙

실제 형상과 패들 반지름으로 여유를 계산한다. 직각형에서 y=265 mm는 여유 0이다.

대표 시험은 [test_u05](../../tests/integration/test_day09.py)의 50행에서 시작한다.

## 설정값

corner_radius_m · 경기면과 패들 치수는 모델 고정값

## 하지 않는 것

모든 경기장을 직각형 경계로 대체하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/safety/court.py) 기준이다.

- `project` 66～77행
- `clearance` 54～63행
- `stop_gap` 80～85행
