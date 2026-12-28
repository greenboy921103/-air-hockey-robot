# 영상 기록 · recording.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 35 녹화 | `Recorder.capture(surface, folder, a, ui_state=None)` | 화면(px)·폴더·경기·UI 상태 → 무음 영상 기록 | R-09, E08 |

## 규칙

화면 프레임을 기록하고 종료 시 영상 길이와 헤더를 마감한다.

대표 시험은 [test_menu_and_record](../../tests/integration/test_integration.py)의 112행에서 시작한다.

## 설정값

녹화 옵션과 출력 크기

## 하지 않는 것

렌더링 결과로 공의 물리 상태를 수정하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/logging/recording.py) 기준이다.

- `Recorder.capture` 66～101행
