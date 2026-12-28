# 명세와 구현 점검표

[구조 대응표](structure.md) · [개발 기록](dev_log.md)

## 1. 모듈별 확인 경로

시작 기준은 9일차 수정 실행본이다. 주 표의 함수명과 인자를 Python 구문 트리로 대조했다. 시험 이름은 이번에 통과한 실제 pytest 항목에 연결했다. 대표 시험은 규칙의 일부를 검증하므로 한 행이 해당 파일의 모든 동작을 보증하지 않는다.

| 층 | 명세 | 구현 파일 | 확인한 규칙 | 대표 시험 |
| --- | --- | --- | --- | --- |
| 공통 | [설정 읽기](spec/config.md) | [config.py](../src/airhockey/config.py) | 게임 시작 전 TOML의 필수 키, 단위별 범위와 유한성을 검사한다. 누락되거나 잘못된 값은 시작 전에 거부한다. | [test_config_boundary](../tests/unit/test_contracts.py) |
| control | [축별 제동](spec/axis.md) | [axis.py](../src/airhockey/control/axis.py) | 제동 여유가 부족하면 희망 속도를 0으로 낮춘다. 한 스텝 명령 변화량은 가속도 한도와 시간 간격의 곱 이하다. | [test_reverse_slew](../tests/unit/test_contracts.py) |
| control | [물리 갱신](spec/lab.md) | [lab.py](../src/airhockey/control/lab.py) | 센서·상태를 갱신하고 허용된 단계에서 부양·접촉·구동을 반영한다. 수평 원판의 투영 반폭은 20 mm다. | [test_static](../tests/unit/test_model.py) |
| control | [양측 패들 제어](spec/rally.md) | [rally.py](../src/airhockey/control/rally.py) | 사람 목표·로봇 목표·명령을 구분하고 시간 간격과 축 상한을 적용한다. | [test_mirror_and_boundary](../tests/integration/test_integration.py) |
| decision | [반구 동작 선택](spec/defense.md) | [defense.py](../src/airhockey/decision/defense.py) | 관측이 끊긴 경우 진행 중인 타격을 그대로 강행하지 않는다. 저속 퍽에는 회수 경로를 선택할 수 있다. | [test_loss_in_stroke](../tests/integration/test_pace.py) |
| decision | [상태 전이](spec/fsm.md) | [fsm.py](../src/airhockey/decision/fsm.py) | 허용된 사건마다 설계의 전이 번호와 도착 상태를 반환한다. 정지 우선, 비허용 사건은 무변화다. | [test_rule](../tests/fsm/test_transitions.py) |
| decision | [득점과 서브](spec/judge.md) | [judge.py](../src/airhockey/decision/judge.py) | 후단이 정확히 골선에 닿으면 0점이다. 초과 후 한 번만 더한다. 승자 확정 뒤 서브를 금지한다. | [test_same_goal_counts_once_across_two_frames](../tests/unit/test_judge.py) |
| decision | [경기 진행](spec/match.md) | [match.py](../src/airhockey/decision/match.py) | 득점과 회수를 구분한다. 3점에 도달하면 승자를 고정하고 새 서브를 차단한다. | [test_r08_mirror](../tests/integration/test_day09.py) |
| decision | [무개입 경로 예측](spec/opponent.md) | [opponent.py](../src/airhockey/decision/opponent.py) | 비개입 경로의 첫 골·귀환·불확실 상태를 구분한다. 첫 벽 충돌 이후의 속도와 남은 시간을 반영한다. | [test_forecast_direct](../tests/unit/test_contracts.py) |
| io | [화면과 입력 변환](spec/live.md) | [live.py](../src/airhockey/io/live.py) | 선택한 화면에 맞춰 마우스 위치를 경기면에 대응한다. 3D 표시 실패 시 대체 화면을 사용한다. | [test_fallback](../tests/integration/test_live.py) |
| io | [시작 메뉴](spec/lobby.md) | [lobby.py](../src/airhockey/io/lobby.py) | F8 잠금 중 시작을 거절한다. 저장할 경기가 없는 시작 메뉴에서 F9만으로 경기를 시작하지 않는다. | [test_s30_s32_before_start](../tests/integration/test_day09.py) |
| io | [장면 생성](spec/model.md) | [model.py](../src/airhockey/io/model.py) | 지정 형상의 장면과 여섯 구동기를 생성한다. 허용 범위 밖의 모델 설정을 거부한다. | [test_xml](../tests/integration/test_channel.py) |
| io | [3D 화면](spec/view3d.md) | [view3d.py](../src/airhockey/io/view3d.py) | 카메라에 맞게 화면과 경기면 좌표를 변환하고 장면을 그린다. | [test_projection_and_rendered_surface](../tests/integration/test_live.py) |
| logging | [영상 기록](spec/recording.md) | [recording.py](../src/airhockey/logging/recording.py) | 화면 프레임을 기록하고 종료 시 영상 길이와 헤더를 마감한다. | [test_menu_and_record](../tests/integration/test_integration.py) |
| logging | [경기 기록](spec/trace.md) | [trace.py](../src/airhockey/logging/trace.py) | 동일 경기의 상태·신호·사건·요약을 같은 출력 폴더에 남긴다. | [test_single_game](../tests/system/test_one.py) |
| perception | [퍽 관측](spec/scan.md) | [scan.py](../src/airhockey/perception/scan.py) | 비활성·적중 없음·정밀 광선 70개 미만이면 None이다. 충분하면 경계 중점 좌표를 반환한다. | [test_scan_disabled_or_empty](../tests/unit/test_contracts.py) |
| perception | [영상 관측 후보](spec/vision.md) | [vision.py](../src/airhockey/perception/vision.py) | 상부와 끝단 영상의 위치를 추정한다. 관측 실패를 유효한 점으로 바꾸지 않는다. | [test_vision_blank](../tests/unit/test_vision.py) |
| perception | [색상 검출 후보](spec/vision_lab.md) | [vision_lab.py](../src/airhockey/perception/vision_lab.py) | 입력 RGB에서 유효한 색상 영역을 찾지 못하면 None이다. | [test_vision_blank](../tests/unit/test_vision.py) |
| 공통 | [실행과 입력](spec/run.md) | [run.py](../src/airhockey/run.py) | 메뉴와 세션을 연결하고 클릭 대기·일시정지·안전 정지를 구분한다. 입력 허가 후 스텝을 진행한다. | [test_menu_during_match](../tests/integration/test_day09.py) |
| safety | [형상과 여유](spec/court.md) | [court.py](../src/airhockey/safety/court.py) | 실제 형상과 패들 반지름으로 여유를 계산한다. 직각형에서 y=265 mm는 여유 0이다. | [test_u05](../tests/integration/test_day09.py) |
| safety | [사건 대조](spec/incident.md) | [incident.py](../src/airhockey/safety/incident.py) | 상충하는 골 증거는 점수 확정 전에 보류한다. 같은 랠리의 기록만 대조한다. | [test_delayed](../tests/integration/test_full.py) |
| safety | [밀대 허가](spec/recovery.md) | [recovery.py](../src/airhockey/safety/recovery.py) | 경로가 막히거나 위치가 불명확하면 허가 대신 원인 코드를 반환한다. | [test_no_push](../tests/unit/test_contracts.py) |
| safety | [골문 정체 복구](spec/rescue.md) | [rescue.py](../src/airhockey/safety/rescue.py) | 미득점 정체 중단 후 정지·위치·경로가 확인된 경우에만 밀대를 사용한다. | [test_path_denied](../tests/integration/test_plus.py) |
| safety | [정지와 재개 감독](spec/rules.md) | [rules.py](../src/airhockey/safety/rules.py) | 유효하지 않은 피드백은 계산 전에 잠근다. 타격 중 미분리가 지속되면 관찰로 복귀하고 이력을 보존한다. | [test_s15_attached](../tests/integration/test_day09.py) |

## 2. 기존 37개 인터페이스 대조

번호는 9일차 software.md의 식별자다. 아래의 일치는 호출 인자 기준이다. 함수명에는 인스턴스 인수 self를 생략했다. 줄 번호는 이 배포본의 코드 기준이다.

| ID와 역할 | 호출 | 구현 위치 | 인자 |
| --- | --- | --- | --- |
| 01 장면 | `build(config)` | [model.py](../src/airhockey/io/model.py) 300～301 | 일치 |
| 02 메뉴 | `Lobby.shuffle()` | [lobby.py](../src/airhockey/io/lobby.py) 33～35 | 일치 |
| 03 입력 | `Session.event(e)` | [run.py](../src/airhockey/run.py) 286～389 | 일치 |
| 04 좌표 변환 | `Display.point(pos)` | [live.py](../src/airhockey/io/live.py) 53～63 | 일치 |
| 05 사람 목표 | `Rally.aim(x, y)` | [rally.py](../src/airhockey/control/rally.py) 135～139 | 일치 |
| 06 진행 | `Session.advance(steps)` | [run.py](../src/airhockey/run.py) 403～446 | 일치 |
| 07 감독 | `Supervision.step()` | [rules.py](../src/airhockey/safety/rules.py) 203～223 | 일치 |
| 08 물리 갱신 | `Lab.step()` | [lab.py](../src/airhockey/control/lab.py) 484～501 | 일치 |
| 09 부양 | `Lab.lift()` | [lab.py](../src/airhockey/control/lab.py) 160～223 | 일치 |
| 10 골문 | `Match.observe_goal()` | [match.py](../src/airhockey/decision/match.py) 57～70 | 일치 |
| 11 투영 | `projection(u)` | [lab.py](../src/airhockey/control/lab.py) 11～14 | 일치 |
| 12 평면 기준 | `has_fully_crossed_goal_line(*, center_mm: float, radius_mm: float, goal_line_mm: float)` | [judge.py](../src/airhockey/decision/judge.py) 4～13 | 일치 |
| 13 점수 | `Scoreboard.observe_goals(*, in_player_goal: bool, in_robot_goal: bool)` | [judge.py](../src/airhockey/decision/judge.py) 23～41 | 일치 |
| 14 서브 | `Scoreboard.serve(side: str)` | [judge.py](../src/airhockey/decision/judge.py) 55～62 | 일치 |
| 15 정체 재개 | `Scoreboard.restart_stalled_rally(side: str)` | [judge.py](../src/airhockey/decision/judge.py) 43～53 | 일치 |
| 16 감지 | `Scan.read(m, d)` | [scan.py](../src/airhockey/perception/scan.py) 40～49 | 일치 |
| 17 대응 | `RecoveryGuard.update(t, obs, pad)` | [defense.py](../src/airhockey/decision/defense.py) 210～319 | 일치 |
| 18 예측 | `forecast(shape, p, v)` | [opponent.py](../src/airhockey/decision/opponent.py) 14～65 | 일치 |
| 19 전략 | `choose(a)` | [opponent.py](../src/airhockey/decision/opponent.py) 68～132 | 일치 |
| 20 목표 제한 | `project(shape, x, y, pad=0.041)` | [court.py](../src/airhockey/safety/court.py) 66～77 | 일치 |
| 21 외곽 | `clearance(shape, x, y, radius=0.035)` | [court.py](../src/airhockey/safety/court.py) 54～63 | 일치 |
| 22 제동 | `stop_gap(shape, x, y, vx, vy, ax, ay)` | [court.py](../src/airhockey/safety/court.py) 80～85 | 일치 |
| 23 축 명령 | `axis(p, v, u, target, lo, hi, cap, acc, dt, gain=18)` | [axis.py](../src/airhockey/control/axis.py) 17～28 | 일치 |
| 24 구동 | `Rally.motor()` | [rally.py](../src/airhockey/control/rally.py) 223～356 | 일치 |
| 25 경기 감독 | `Match.manage()` | [match.py](../src/airhockey/decision/match.py) 269～396 | 일치 |
| 26 전이 | `Referee.apply(event)` | [fsm.py](../src/airhockey/decision/fsm.py) 64～69 | 일치 |
| 27 사건 대조 | `reconcile(a, e)` | [incident.py](../src/airhockey/safety/incident.py) 22～123 | 일치 |
| 28 밀대 허가 | `Supervisor.allow_push(a)` | [recovery.py](../src/airhockey/safety/recovery.py) 201～214 | 일치 |
| 29 정체 복구 | `begin(a, *, trial=False, automatic=False)` | [rescue.py](../src/airhockey/safety/rescue.py) 40～110 | 일치 |
| 30 서브 준비 | `Match.serve_safe()` | [match.py](../src/airhockey/decision/match.py) 247～267 | 일치 |
| 31 비상 재배치 | `Match.manual_restart()` | [match.py](../src/airhockey/decision/match.py) 87～127 | 일치 |
| 32 화면 | `Display.draw(img, tag='')` | [live.py](../src/airhockey/io/live.py) 191～406 | 일치 |
| 33 물리 화면 | `View.draw(a, out, dual=False)` | [view3d.py](../src/airhockey/io/view3d.py) 104～141 | 일치 |
| 34 기록 | `Log.snapshot()` | [trace.py](../src/airhockey/logging/trace.py) 30～70 | 일치 |
| 35 녹화 | `Recorder.capture(surface, folder, a, ui_state=None)` | [recording.py](../src/airhockey/logging/recording.py) 66～101 | 일치 |
| 36 보조 관측 | `Fusion.read(m, d)` | [vision.py](../src/airhockey/perception/vision.py) 70～87 | 일치 |
| 37 색상 실험 | `ColorFusion.detect(m, d, name, rgb)` | [vision_lab.py](../src/airhockey/perception/vision_lab.py) 16～65 | 일치 |

## 3. 명세와 구현의 차이 및 후속 점검

| 확인 대상 | 판정 | 근거와 조치 |
| --- | --- | --- |
| 시작 전 잠금·해제 | 일치 | 메뉴 F8·F9와 기존 세션 전환은 test_day09에서 확인했다. 시작과 해제를 구분한다 |
| U-07 거리 센서 | 일치 | 비활성·빈 관측·69개에서 관측 없음, 70개에서 유효 중심을 반환했다 |
| U-10 밀대 | 일부 확인 | 차단 및 유효하지 않은 위치를 독립 검사했다. 승자 확정과 회수 억제는 통합 사례와 함께 본다 |
| S-01～42 | 상태와 번호 일치 | 67개 출발 조건을 각각 호출했다. 개별 전이의 모든 부수 효과와 자연 발생을 뜻하지 않는다 |
| S-15 결과 재검토 | 일부 확인 | 미분리 상태의 전이와 접촉이 끊긴 대조군을 확인했다. 다른 사유의 실제 발생은 미확인이다 |
| V06 신호 이상 | 일부 확인 | NaN과 보호 신호는 확인했다. 외부 시간 역행과 고정값 검출을 실물에서 검증하지 않았다 |
| 기록 34 | 표현 정정 및 구현 보완 | 프레임 데이터는 물리 실행 중 작성한다. Log.snapshot은 버퍼와 부속 파일을 정리한다. 득점의 세 종류를 구별했다 |
| 수치 분리 | 부분 적용 | 관측 주기, 제동, 형상 반경, 일부 물리 설정을 분리했다. 모델 치수, 일부 생성자 기본값과 판정 공차는 아직 코드에 있다 |
| 사용자 인수 | 미확인 | 자동 경기는 실사용 평가에서 제외한다. 기존 멈춤 신고와 이번 로그 보완의 인과관계는 확인하지 않았다 |

## 4. 기존 시험 보존 확인

기존 15개 시험 파일에서 136개 함수 이름을 모두 보존했다. 모듈 이동으로 가져오기 위치, 모의 객체 경로와 XML 폴더 기준을 고쳤다. 비교 전용 경로를 반영한 뒤에는 시험 입력·기대값을 수정하지 않았다. 최초 전체 실행에 실패한 한 경기 시험은 그대로 유지하고, 기록 문제에 대한 세 사례를 추가한 뒤 구현을 수정했다. 시험 파일 22개의 내용을 수정 전후로 비교했다. 여기에는 패키지 초기화용 파일 두 개가 포함된다.
