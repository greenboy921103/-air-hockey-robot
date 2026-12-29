# 무개입 경로 예측 · opponent.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 18 예측 | `forecast(shape, p, v)` | 형상·위치(m)·속도(m/s) → 사건 종류·예상 시간(s 또는 없음)·가로 위치(m 또는 없음)·반사 수 | K07·08, E09 |
| 19 전략 | `choose(a)` | 경기 객체의 관측·상대 설정 → 개입 여부와 목표 갱신 | K08, E09 |

## 규칙

비개입 경로의 첫 골·귀환·불확실 상태를 구분한다. 첫 벽 충돌 이후의 속도와 남은 시간을 반영한다.

대표 시험은 [test_forecast_direct](../../tests/unit/test_contracts.py)의 34행에서 시작한다.

## 설정값

observation_hz, corner_radius_m · 반사율은 근사값

## 하지 않는 것

예측만으로 점수를 더하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/decision/opponent.py) 기준이다.

- `forecast` 14～65행
- `choose` 68～132행
