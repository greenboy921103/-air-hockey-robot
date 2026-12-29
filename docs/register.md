# 에어하키 로봇 산출물 목록

새싹 로봇운용 SW · 김용현 · 2026-12-29

[실행 안내](../README.md) · [현재 개발 기록](dev_log.md) · [이전 산출물의 버전 이력](../archive/day01-09/docs/register.md)

## 현재 구현 · 10일차

| 교안 항목 | 파일 또는 폴더 | 확인할 내용 |
| --- | --- | --- |
| 구조 대응표 | [structure.md](structure.md) | 9일차 인터페이스와 여섯 층의 관계 |
| 개발 환경 | [pyproject.toml](../pyproject.toml) · [uv.lock](../uv.lock) · [프로젝트 지침](../AGENTS.md) | Python 3.12, 의존성 및 작업 범위 |
| 설정과 물리 환경 | [설정](../config/) · [모델](../models/) · [장면](../scenes/) | 실험과 게임에 공통으로 쓰는 모델 및 비교용 장면 |
| 모듈 명세와 검토 | [명세 24개](spec/) · [점검표](review.md) | 37개 인터페이스, 실제 코드와 대표 시험 |
| 구현 | [실행 진입점](../run.py) · [패키지](../src/airhockey/) | 입력, 판단, 구동, 안전, 기록 경로 |
| 시험 | [단위](../tests/unit/) · [전이](../tests/fsm/) · [통합](../tests/integration/) · [시스템](../tests/system/) | pytest 자동 검증 대상 |
| 개발 기록 | [dev_log.md](dev_log.md) | 최초 실패, 원인, 수정, 재검사 및 한 경기 대조 |

## 설계와 시험 근거 · 1～9일차

| 일차 | 작업 | 기록 |
| --- | --- | --- |
| 1 | 목적과 범위 | [차터](../archive/day01-09/docs/charter.md) |
| 2 | 문제와 요구사항 | [문제](../archive/day01-09/docs/problem.md) · [요구사항](../archive/day01-09/docs/requirements.md) |
| 3 | 득점 판정과 경계 시험 | [당시 코드](../archive/day01-09/src/judge.py) · [당시 시험](../archive/day01-09/tests/test_judge.py) |
| 4 | 초기 구조와 MuJoCo 장면 | [구조](../archive/day01-09/docs/architecture.md) · [장면](../archive/day01-09/docs/scene.md) |
| 5 | 기능과 대안 검토 | [기능](../archive/day01-09/docs/functions.md) · [개념 설계](../archive/day01-09/docs/concept.md) |
| 6 | 기구와 가동 범위 | [기구 설계](../archive/day01-09/docs/mechanism.md) |
| 7 | 구동·센서·부품 | [구동](../archive/day01-09/docs/drive.md) · [센서](../archive/day01-09/docs/sensors.md) · [부품](../archive/day01-09/docs/bom.md) |
| 8 | 경기 흐름과 위험 | [동작 설계](../archive/day01-09/docs/behavior.md) · [위험 검토](../archive/day01-09/docs/risk.md) |
| 9 | 새 물리 환경의 설계와 재검증 | [구조서](../archive/day01-09/docs/software.md) · [시험 목록](../archive/day01-09/docs/tests.md) · [작업 계획](../archive/day01-09/docs/wbs.md) · [보고서](../archive/day01-09/docs/evidence/day09/report.md) |

이전 제출 시점별 원본은 [보관 안내](../archive/README.md)에 연결했다. 사용자의 실제 한 경기 인수와 미해결 멈춤 신고는 [현재 확인 범위](review.md)를 따른다.
