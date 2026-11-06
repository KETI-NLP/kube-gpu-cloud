# 기동 전 중단 사고 접수와 보존 참조

2026-11-06 · 최초 구현 기반 `08a70daa` · 현재 중앙 `a1a76d6a` / schema068 · gateway `f6f4b9d8` 유지.
[직전 중단](original-bootstrap-maintenance-cut.md) · [유지보수 사전 검사](maintenance-admission-exit.md) ·
[현재 상태](status.md) · [검증](../evidence/incident-pre-native-custody-2026-11-06.json).

후속 [실제 공급과 중앙 보존](incident-custody-installed-supply.md)을 완료했다. 같은 중앙의 API/CLI로 원래 참조를
보존하고 별도 같은 key 재생을 확인했다. 아래105/신규30은 최초 소스 구현 시험 이력이며,
후속 설치본443·실제 공급 결과와 합산하지 않는다. 원문 검증·현재 자원 회수/장치 재수용과 최종 보류 반환은 아직이다.

## 실제 사고 접수와 원래 실행 차단

기존 공식 `incident-request`로 group `cc0faedb-57e3-4c1d-a9ff-fde8e68c402c`의 중단을 접수했다.
사고 ID는 `0cd14f4c-a948-416f-8b8f-c7006296eaac`이며 상태는 `AwaitingFencing`이다.
기존 실행 retirement가 원래 attempt의 create/start/device-allow를 영구 거절하고 같은 장치의 새
플랫폼 실행은 사고 quarantine으로 차단한다. 이는 중앙 실행 권한 차단이지 커널 종료·물리 반환 증명이 아니다.

공식 CLI 접수와 별도 프로세스의 같은 요청/key 재생, 공식 incident/group 조회로 같은 불변 영수증과
retirement/quarantine을 확인했다. gp_api의 verify-full TLS·READ ONLY 스냅샷에서 사건·감사·멱등성만
각1행 추가됐고 나머지32테이블은 불변이다. 재생 뒤에는35테이블 전체가 같았다.
GPU2·Credit780μC Unknown, 원래 workload/attempt·사용량·원장·이전 종결 사고는 보존했다.

guard2 철회는 이전 자동 안전 검토의 거절 이후 재시도하지 않았다. host/GPU/driver·서비스·source/키·
reset/reboot 변경은0이다. 정확한 전역 정책 범위의 확인 요청은 남아 있지만 이 독립적인 사고 접수는 진행했다.

## 보존 참조 API와 CLI

원래 bootstrap S1·준비·종료 자료를 사고와 연결하는 참조 보존 API/CLI를 구현했다.
최초 구현 증분에서는 미공급이었고, 후속 공급 증분에서 같은 중앙의 실제 API 보존·멱등 재생을 완료했다.

| 작업 | API | CLI |
| --- | --- | --- |
| 참조 조회 | GET `/api/v1/user-serving-deployments/{id}/incident/custody` | `gpuctl serving incident-custody ID` |
| 최초 참조 보존 | POST 같은 경로, If-Match·Idempotency-Key | `gpuctl serving incident-custody-retain ID input.json --revision REV --key KEY` |

입력은 원래 incident ID·request/plan SHA, `incident-pre-native-custody/v1` 문서와 reason이다.
문서는 cluster/group/attempt와 순서가 고정된 node/rank·역사적 boot/native attempt,
준비/template/S1/종료 artifact SHA와 원래 terminal 기록을 담는다. 전체64KiB, 노드16개,
참조 S1 파일 크기1MiB 상한을 적용하고 중복 신원·임의 필드/자격·잘못된 종료 유형을 거절한다.

서버는 원래 요청과 현재 계획·실행/노드 바인딩을 대조한 뒤 기존 `serving_group_events`에
`LostEvidencePreNativeCustodyRetained`를 기록한다. 사건·감사·멱등 응답은 같은 트랜잭션이다.
별도 회계기·테이블·migration은 추가하지 않는다. 접수 없는 참조, 다른 대상·CAS·요청/hash 변경은 거절한다.
기존 현재 관리자 검사와 잠금을 재사용하며 replay 전에도 현재 권한을 확인한다.

## 참조와 권위의 경계

상태는 `ForensicReferencesRetained`다. `historical_reference_only=true`,
`artifact_bytes_verified=false`이며 execution/fence/device-reaccepted/physical-return/정산/예약·Credit
반환 권한은 모두 false다. 서버는 원문 파일을 가져오거나 서명을 검증한 것으로 표시하지 않는다.
종료 JSON·해시·빈 S1은 운영자의 보존 참조이지 독립적인 GPU 회수 근거가 아니다.

`target_snapshot_current`는 원래 요청과 현재 대상의 일치만 뜻한다. 역사적 boot가 현재 boot라는
뜻이 아니며 커널의 현재성·자격 회수·장치 재수용을 증명하지 않는다. 원래 참조 사건 자체는 자기 계획을
무효화하지 않지만 실제 관측/head·재계획이 바뀌면 이 값은 false가 되고 원래 기록은 그대로 읽힌다.
사고 종결 뒤에도 참조는 역사로 읽히며 현재 권위로 재승격하지 않는다.

참조 제출자의 actor도 기존 사고 기여자 집합에 포함한다. 자료 보존에 참여한 계정이 나중에
독립 심사자라고 자칭할 수 없다. 최종 사고 결정은 계속 별도의 적격 근거와 기존 중앙 심사를 요구한다.

## 원래 자료의 실제 대조

같은 사고의 두 실제 bootstrap ready·S1 export·원래 structured terminal을 다시 읽었다.
S1 metadata 원문24,576바이트의 SHA·크기와 원래 header/head를 대조했고 terminal exit0 두 개를
참조 문서로 준비해 새 typed 계약을 검증했다. 새 PID/FD/owner·source·서명 원문은 만들지 않았다.
이 로컬 자료 대조는 새 API의 실제 중앙 보존이나 할당/fence/정산 수용이 아니다.

## 관련 검증

새 `/tmp` PostgreSQL/API에서 보존 참조·기존 사고 접수·원래 실행 retirement·최종 사고 결정의
관련4전체파일105개를 수집/실행해 모두 통과했다. 신규30개, 실패/오류/skip/중복0, 기존 경고2건이다.
전체 수집 ID와 JUnit ID 및 전후2,471 source SHA가 같다. Ruff/format7·mypy6·감사41참조를 대조했다.
예비 새 파일28통과는 최종105에 더하지 않는다. 최초 스타일 검사 중단은 pytest 실행 전이며 포맷을 보정했다.

잘못된 대상·CAS·권한 철회·같은/다른 key 경쟁·응답 유실 뒤 재시작·감사 실패의 원자 rollback,
명시적 재계획 뒤 역사 보존과 독립 심사자 분리를 시험했다. 해시/terminal 참조가 기존 최종 사고
결정의 누락된 host 근거를 채울 수 없음을 확인했다. 서명 host/CUDA·Kubernetes는 TEST이며 실제 GPU 수용이 아니다.
이번 전체 저장소 수집/전수 실행은0이고 과거35,652는 수집만이다.

## 다음 필수 작업

완료된 같은 중앙의 API/CLI 공급·참조 보존을 반복하지 않는다. 다음은 `custody_sha256`와
현재 incident/quarantine cut을 생산자 입력에 고정하고, 원래 종료 자료와 현재 중앙 차단을
적격한 현재 자원 회수·장치 재수용 생산자/심사에 연결해야 한다.
참조만으로 기존 최종 사고 결정을 통과시키거나 과거 kernel transition·driver 영수증을 새 실행에 대입하지 않는다.
새 기동 전 중단의 비재부팅 복구 근거 연결과 최종 보류 반환은 아직 미완료다. reset/reboot를 기본 절차로 반복하지 않는다.

복구 뒤 같은 GPU 정상 계산·원문/headACK·종료/차단·비영 중앙 정산·예약 반환과 지원 다중노드 P1,
같은 설치 P2 사용자 여정, P3 비영 원장 복원·운영·고정RC/최종 전수가 남아 있다. 첫 배포판은 미완료다.
