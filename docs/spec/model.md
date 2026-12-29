# 장면 생성 · model.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 01 장면 | `build(config)` | Config의 형상·치수(mm)·물리 간격(s) → MuJoCo 모델, 내부 길이 m | D07·12, K03·07 |

## 규칙

지정 형상의 장면과 여섯 구동기를 생성한다. 허용 범위 밖의 모델 설정을 거부한다.

대표 시험은 [test_xml](../../tests/integration/test_channel.py)의 27행에서 시작한다.

## 설정값

physics, corner_radius_m · MJCF 기하값은 고정

## 하지 않는 것

최종 규격을 시험 결과만으로 정하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/io/model.py) 기준이다.

- `build` 300～301행
