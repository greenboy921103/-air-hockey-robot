# 시작 메뉴 · lobby.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 02 메뉴 | `Lobby.shuffle()` | 메뉴 상태 → 전략·성향 코드 갱신 | K08, E09 |

## 규칙

F8 잠금 중 시작을 거절한다. 저장할 경기가 없는 시작 메뉴에서 F9만으로 경기를 시작하지 않는다.

대표 시험은 [test_s30_s32_before_start](../../tests/integration/test_day09.py)의 103행에서 시작한다.

## 설정값

선택한 형상·전략·성향·반응

## 하지 않는 것

기존 세션의 안전 해제를 새 경기로 대체하지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/io/lobby.py) 기준이다.

- `Lobby.shuffle` 33～35행
- `Lobby.event` 44～85행
- `Lobby.transition` 37～42행
