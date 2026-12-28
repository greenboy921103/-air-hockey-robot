# 밀대 허가 · recovery.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 28 밀대 허가 | `Supervisor.allow_push(a)` | 단계·퍽 위치(m)·감독 상태 → 빈 문자열 또는 거부 사유 | K06, V04 |

## 규칙

경로가 막히거나 위치가 불명확하면 허가 대신 원인 코드를 반환한다.

대표 시험은 [test_no_push](../../tests/unit/test_contracts.py)의 40행에서 시작한다.

## 설정값

회수로 모델과 퇴피 공차

## 하지 않는 것

허가만으로 점수를 바꾸지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/safety/recovery.py) 기준이다.

- `Supervisor.allow_push` 201～214행
