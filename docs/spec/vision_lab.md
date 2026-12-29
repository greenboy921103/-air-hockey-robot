# 색상 검출 후보 · vision_lab.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 37 색상 실험 | `ColorFusion.detect(m, d, name, rgb)` | 가상 카메라 영상 자료 → 후보 위치(m) 또는 누락 | D14, E05 |

## 규칙

입력 RGB에서 유효한 색상 영역을 찾지 못하면 None이다.

대표 시험은 [test_vision_blank](../../tests/unit/test_vision.py)의 7행에서 시작한다.

## 설정값

RGB 임계값은 후보 구현 안에 유지

## 하지 않는 것

색상 마스크를 득점 판정에 쓰지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/perception/vision_lab.py) 기준이다.

- `ColorFusion.detect` 16～65행
