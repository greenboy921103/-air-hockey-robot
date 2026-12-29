# 설정 읽기 · config.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 설정 | `load_settings(file)` | 경로 → 검증된 설정 사전 | 9일차 WBS 3.3 |

## 규칙

게임 시작 전 TOML의 필수 키, 단위별 범위와 유한성을 검사한다. 누락되거나 잘못된 값은 시작 전에 거부한다.

대표 시험은 [test_config_boundary](../../tests/unit/test_contracts.py)의 49행에서 시작한다.

## 설정값

설정 전체

## 하지 않는 것

센서나 점수 상태를 바꾸지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/config.py) 기준이다.

- `load_settings` 8～36행
