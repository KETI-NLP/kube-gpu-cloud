# 중앙 user-worker 종료와 단일 gateway 소비자 인계

2026-11-01 · 기반 `f79752b0` · v0.829 후속 / schema066.
[검증 요약](../evidence/operating-user-worker-handoff-2026-11-01.json).

## 수용한 범위

중앙 제품 namespace의 원래 `gpu-platform-user-serving-worker` 한 개를 중지하고,
앞서 수용한 gateway의 user-worker 한 개를 유지하는 실제 인계를 완료했다.
공개 `scripts/pilot_user_worker_handoff.py`의 `prepare` / `pause` / `verify`로 실행한다.
기존 CPU 관측과 gateway 복구 코어의 내구 CAS를 재사용하며 새 회계나 GPU 권위를 만들지 않는다.

계획은 원래 제품 CREATE 원장·원래 설치 body/marker·정상 runtime rollout receipt와
그 전 Deployment로부터 현재 spec을 다시 구성한다. 저장한 현재 spec만 믿지 않는다.
현재 cluster/node UID와 boot·역할/CA/SNI·scope 승인/만료·catalog consumer·gateway 두 Pod의
원래 CREATE/설정 UID와 body·실제 worker 서버 child1을 효과 전후 재검사한다.
권한·UID·설정·원본·디렉터리 교체나 불명확한 효과는 거절한다.

변경은 원래 Deployment UID/RV CAS로 `replicas: 1 → 0` 한 건뿐이다.
나머지 spec·API·일반 worker·scope worker·DB/PVC·Secret·RBAC는 변경하지 않는다.
기존 `pilot_gateway_recovery.guarded_cas_step`의 fsync intent·exclusive writer·원래 UID/RV·
불변 완료 기록·응답 유실 시 재전송 금지·정확 replay를 사용한다.
기존 gateway `cas_step`은 원래 정확 계약 검증을 유지한 채 같은 코어로 진입한다.

## CPU와 DB의 종료 증거

`pilot_cpu_consumer`는 기존 scope-worker와 이번 user-worker 두 명시적 profile만 지원한다.
SA·정확한 두 컨테이너/image·Pod spec·CRI 신원·node/boot를 고정한다.
기존 승인 hostPID/read-only host-root toolkit helper에 공개 코드만 stdin으로 전달한다.
host 설치·신호·BPF·GPU 호출·서비스/노드 변경은 없다.

dry-run 뒤 원래 두 CPU 컨테이너의 kernel pidfd를 준비한 다음 intent와 실제 CAS를 발행한다.
현재 target과 권한을 다시 확인하며 watcher가 종료된 상태에서는 새 CAS를 발행하지 않는다.
정상 종료에서는 두 pidfd의 실제 exit를 기록한다. 이후 host root/user/PID namespace/proc
가시성·CRI RuntimeReady·같은 boot 아래 전체 cgroup census 두 번에서 잔존0을 요구한다.
응답/watcher 기록 유실 뒤에는 원래 intent의 현재 readback과 새 완전 census/DB 증거로
재검증한다. Pod/API 부재만으로 인계를 완료하지 않는다.

DB는 원래 `gp_user_serving_worker` 자격과 verify-full TLS를 사용한다.
매번 새 READ ONLY transaction에서 자기 역할의 **퇴역 Pod IP** 연결과
`control.serving_commands`의 Ready/Issued 수를 조회한다.
gateway도 같은 역할을 쓰므로 역할 전체의 연결0을 요구하거나 정상 gateway 연결을 죽이지 않는다.
역사적 Unknown은 활성 발행 명령으로 바꾸지 않으며 timeout/수동 SQL로 해제하지 않는다.
진단 연결은 세션 종료까지 유지해 기존 TLS forward의 peer-reset 문제를 피한다.

## 실제 pilot 결과

세 노드 Ready·W1 같은 UID/boot·기존 helper UID를 확인했다.
같은 R2·프로젝트·Ready scope에서 준비는 쓰기0이었다. 중지 전 verify는 PauseIncomplete로 거절됐다.

- 중앙 Deployment `efee8455-af17-4a50-b01a-ea15843746ae`: 실제 CAS1, 같은 UID, replica0.
- 퇴역 Pod `bf2987c8-7e79-44da-9970-207626a8d200`: product/refresh-route-token 두 pidfd exit.
- 첫 완전 CPU census: 각각595개 프로세스 조회, 대상 잔존0/0.
- 자기 역할의 퇴역 Pod DB 연결1→0, Ready/Issued0, 다른 IP의 gateway DB 연결1 보존.
- 별도 verify와 정확 pause replay: 추가 CAS0/새 watcher0. 총 세 번의 완전 CPU/DB 재검증.
- gateway 두 Pod의 기존 UID/restart0·실제 서버 child 유지, 원래 API/scope worker/DB 신원 유지.
- 설치된 공식 CLI GET5/5, 자체 projected SSR2·SSAR4허용/8거절.
- 외부 TLS: health200/무인증401/사용자200, 잘못된 CA와 이름 거절.
- 같은 Draft1/Ready scope·quota 예약0·Credit held0 관측.

이 결과의 GPU 물리 반환·fence·재실행 차단·회계 권위는 명시적으로 false다.
GPU 작업/사용자 명령·DB 데이터·Unknown·Credit·quota·원장 변경0이다.

## 로컬 시험과 실패 기록

고정4,729파일 SHA에서 관련8전체파일 **506수집/506실행/506통과**, 신규60이다.
실패/오류/skip/중복/잔여 임시PG0·정상 exit0·Ruff4/mypy3을 확인했다.
새 `/tmp` PostgreSQL의 실제 TLS/역할 읽기 전용 시험, 자기 로컬 프로세스 pidfd 시험과
합성 Kubernetes/원장/CAS/응답 유실/경쟁/재개 시험을 실제 pilot 결과와 구분한다.
현재 프로젝트 전체 수집/전수는 실행하지 않았다. 옛33,847 통과는 `6ead2f77`의 이력이다.

초기 focused126은 신규46 단계였다. 어댑터14개 추가 후 fixture의 대문자 DNS 이름,
다음 누락 import 때문에 각각126통과/준비오류14로 종료됐다. 제품 조건을 완화하지 않고
fixture와 모의 context를 고쳤다. 이후 focused140과 선택14를 최종506에 더하지 않는다.
standalone pytest의 모듈 경로 오류·운영 wrapper의 모듈 별칭/import·system Python의
pidfd 미지원 오류는 효과 전 실패였다. 지원되는 설치 Python으로 실행했다.

공식 검사 wrapper는 모든 개별 결과를 저장한 뒤 마지막 출력 파일명에서 실패했다.
개별 terminal/CLI/권한/TLS 결과와 현재 UID를 독립 확인했다. wrapper 전체 성공으로
바꾸거나 결과 파일을 덮어쓰지 않았다. 후속 복사용 출력 경로만 수정했으며 재실행하지 않았다.
초기 Ruff 진단도 최종 정적 검사 성공과 구분한다.

## 보존과 운영 인계

원래 handoff `/tmp` 디렉터리0700·계획0600·내구 intent/done·CPU/DB 증거와
backup 마운트의 같은 SHA 계획 사본1을 보존했다. 사본은 현재 권위나 원래 경로의 대체물이 아니다.
효과가 불명확하면 원래 intent와 실제 UID/spec를 확인하고 자동 재전송하지 않는다.
완료 replay도 현재 승인/범위/gateway·CPU/DB를 새로 확인한다.
obsolete 중앙 replica1을 자동 복구하면 중복 소비자가 되므로 다시 켜지 않는다.

각 자기 TLS forward/임시 DSN/CA는 정리됐다. 원래 두 제품/gateway 설치 원장과
engine3 원장·직전293참조·제품933/3ab·SQL001..066·uv.lock·원본11/동결45를 보존했다.
보존35DB는 시작/migrate하지 않았다. 새 audit는113개 참조를 고정한다.
비밀·키·DSN 원문은 출력하거나 커밋하지 않는다.

## 다음 필수 작업

**P1-O3/R2:** 같은 단일 gateway에서 현재 source/boot·승인/TTL/예산을 확인하고 실제 사용자
LWS/GPU 실행의 NRI/raw/archive/headACK/current·응답 유실/재전송/재시작을 검증한다.
독립 allocation/fence의 적격 증거를 기존 중앙 심사와 usage/release·원장·Credit의
비영 원자 정산으로 연결하고 다중노드 결과/진척·ETA/중지·drain을 수용한다.
완료 CPU handoff/scope/engine3/RBAC를 다음 작업으로 반복하지 않는다.

이후 동일P2 공식 설치물/사용자 여정 → P3 활성 세대 반복 복구·장애/backup·restore·
RPO/RTO/runbook·고정RC전수다. 현재 CLI의 완료를 일반 GPU fencing이나 모든 후속 세대
복구 완료로 확대하지 않는다. 첫 배포판은 아직 미완료다.
