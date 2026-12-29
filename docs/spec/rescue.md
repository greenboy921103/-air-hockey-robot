# 골문 정체 복구 · rescue.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 29 정체 복구 | `begin(a, *, trial=False, automatic=False)` | 경기 객체·시험 및 자동 여부(bool) → 복구 시도 결과·반환 상태 | K06, E07 |

## 규칙

미득점 정체 중단 후 정지·위치·경로가 확인된 경우에만 밀대를 사용한다.

대표 시험은 [test_path_denied](../../tests/integration/test_plus.py)의 362행에서 시작한다.

## 설정값

K06, 위치·속력 공차는 내부

## 하지 않는 것

일반 랠리나 임의 구석에 허용을 확대하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/safety/rescue.py) 기준이다.

- `begin` 40～110행
