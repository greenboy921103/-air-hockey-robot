# 혼자서도 즐기는 1대1 에어하키 로봇

새싹 로봇운용 SW · 김용현 · MuJoCo 4.0.1 · Python 3.12

마우스로 파란 패들을 조작해 로봇과 3점 선승 경기를 한다. 퍽 전체가 유효한 골선을 넘어가면 1점이다. 비결승 골에서는 실점한 쪽이 같은 퍽을 회수하고 다음 서브를 준비한다. 양쪽 모두 같은 MuJoCo 경기장에서 움직인다.

**현재 개발 기준은 10일차 모듈 구현본이다.** 저장소 최상위에서 바로 실행한다. 게임과 시험이 같은 물리 모델을 사용한다. 로봇은 가상 거리 센서로 퍽을 관측하고, 영상 센서는 별도 비교에 사용한다.

[일차별 제출물](docs/register.md) · [구조 대응표](docs/structure.md) · [모듈 점검표](docs/review.md) · [개발 기록](docs/dev_log.md) · [이전 설계와 실험](archive/README.md)

## 바로 실행하기

저장소를 복제하거나 전체 ZIP을 풀고, `pyproject.toml`과 `play.cmd`가 있는 폴더를 VS Code로 연다. Python 3.12와 uv를 사용한다. 처음에는 의존성 설치를 위한 인터넷 연결이 필요하다. Windows에서는 **play.cmd**로 게임을, **check.cmd**로 자동 검사를 시작한다.

1. 메뉴에서 상대 성향과 전략을 정하거나 무작위로 선택한다. Enter를 누르고 파란 패들을 클릭한다.
2. 마우스로 퍽을 친다. 사람이 실점하면 회수와 배치가 끝난 뒤 파란 패들을 다시 클릭한다.
3. Space는 일시정지, 1·2·3은 화면 전환이다. F8은 잠금이다. 원인을 확인하고 F9로 해제해도 바로 구동하지 않는다. 화면의 재개 안내를 따른다.

### 터미널 또는 VS Code

```powershell
uv sync --frozen
uv run --frozen python run.py --shape round --strategy D --damped --shield --menu --record
```

자동 검사는 다음 두 명령으로 실행한다. 두 번째 명령은 9일차 자동 경기 0번의 입력을 재생한다. 비교를 위해 R150·전략 A·상황 적응·표준을 사용한다. 기본 플레이의 초기 전략은 D다.

```powershell
uv run --frozen python -m pytest -q
uv run --frozen python run.py --auto
```

자동 경기는 runs/auto-로 시작하는 새 폴더에 summary.json과 경기별 로그를 쓴다. 직접 플레이 기록은 runs/play 아래에 작성한다. 자동 경기와 실제 사용자 기록은 따로 평가한다. 생성된 기록, 가상환경과 캐시는 제출본에서 제외했다.

## 설계에서 구현까지

| 찾는 내용 | 확인 위치 |
| --- | --- |
| 사람이 서브하고 로봇이 반구하는 과정 | [시작 코드](run.py) · [입력과 실행](src/airhockey/run.py) · [상태 전이](src/airhockey/decision/fsm.py) |
| 로봇의 판단과 이동 한계 | [설정](config/game.toml) · [전략](src/airhockey/decision/opponent.py) · [제동](src/airhockey/control/axis.py) |
| 10일차 제출물 | [구조](docs/structure.md) · [명세](docs/spec/) · [시험](tests/) · [모듈](src/airhockey/) · [개발 이력](docs/dev_log.md) |
| 9일차 설계와 재검증 근거 | [구조서](archive/day01-09/docs/software.md) · [시험 목록](archive/day01-09/docs/tests.md) · [재검증 보고서](archive/day01-09/docs/evidence/day09/report.md) |
| 1～8일차의 문제 정의와 모델 개발 과정 | [당시 소개](archive/day01-09/README.md) · [실험과 판단 근거](archive/day01-09/docs/experiments.md) |

## 10일차에 확인한 것

물리 모델과 제어 규칙을 유지하며 여섯 층으로 재배치했다. 기존 판에서 양쪽 골 신호 충돌만 남기던 signals.csv에 정상 득점과 재검토로 확정된 득점도 기록한다. 동일한 자동 경기에서 점수와 물리 궤적은 유지됐다. 정상 득점이 재개까지 이어지는지 볼 때는 signals.csv, transitions.csv와 events.csv를 함께 읽는다.

실제 사람이 끝까지 경기한 증거와 기존 멈춤 신고 두 건의 원인은 별도 검토 대상으로 남아 있다. 실물 로봇 제어용으로 검증한 프로그램은 아니다.
