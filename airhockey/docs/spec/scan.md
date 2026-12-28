# 퍽 관측 · scan.py

작성 및 코드 대조 AI 지원 · 김용현 검토 전 · [구조 대응표](../structure.md)

## 함수

| ID | 함수 | 입력과 출력 | 근거 |
| --- | --- | --- | --- |
| 16 감지 | `Scan.read(m, d)` | 모델·물리 자료의 광선 적중 표식 → 퍽 평면 위치(m) 또는 None | D14, E05 |

## 규칙

비활성·적중 없음·정밀 광선 70개 미만이면 None이다. 충분하면 경계 중점 좌표를 반환한다.

대표 시험은 [test_scan_disabled_or_empty](../../tests/unit/test_contracts.py)의 18행에서 시작한다.

## 설정값

게임 관측 시점은 observation_hz, 광선망은 Scan 내부

## 하지 않는 것

실제 퍽 중심을 직접 읽어 정답으로 넘기지 않는다.

## 구현 대조

[구현 파일](../../src/airhockey/perception/scan.py) 기준이다.

- `Scan.read` 40～49행
