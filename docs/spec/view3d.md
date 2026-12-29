# 3D 화면 · view3d.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 33 물리 화면 | `View.draw(a, out, dual=False)` | 물리 장면·시점 → 3차원 화면(px) | D07, E08 |

## 규칙

카메라에 맞게 화면과 경기면 좌표를 변환하고 장면을 그린다.

대표 시험은 [test_projection_and_rendered_surface](../../tests/integration/test_live.py)의 33행에서 시작한다.

## 설정값

MuJoCo 카메라와 뷰포트

## 하지 않는 것

관측 센서나 물리 계산의 대체물로 사용하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/io/view3d.py) 기준이다.

- `View.draw` 104～141행
