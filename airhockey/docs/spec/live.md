# 화면과 입력 변환 · live.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 04 좌표 변환 | `Display.point(pos)` | 화면 좌표(px) → 경기면 목표점(m) 또는 미확정 | D06·14, R-02 |
| 32 화면 | `Display.draw(img, tag='')` | 경기·화면 모드 → 장면과 상태 표시(px) | K01, E08 |

## 규칙

선택한 화면에 맞춰 마우스 위치를 경기면에 대응한다. 3D 표시 실패 시 대체 화면을 사용한다.

대표 시험은 [test_fallback](../../tests/integration/test_live.py)의 114행에서 시작한다.

## 설정값

표시 모드 및 화면 크기

## 하지 않는 것

픽셀 좌표를 미터로 해석하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/io/live.py) 기준이다.

- `Display.point` 53～63행
- `Display.draw` 191～406행
