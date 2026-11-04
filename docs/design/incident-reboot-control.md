# 사고 유지보수의 단회 정상 재부팅 제어

2026-11-04 · 기반 `c814e993` · v0.829 후속 / schema067 유지.
[사전 pin·커널 전환 이력](incident-maintenance-history.md).

후속 [중앙 사용자 추론 실행 격리](incident-launch-quarantine.md)에서 원래 사고 사건과
노드 UID를 새 prepare/start/worker/runtime 권한 거절에 연결했다. 실제 host/Kubernetes fence와
driver 재수용·사고 회계는 별도이며 아래 재부팅 제어를 반환 권한으로 승격하지 않는다.

## 목적과 한계

기존 사고 유지보수의 Before/Dispatch/After journal을 실제 **정상 systemd reboot 요청**과 연결했다.
새 과거 Owned owner를 만들거나 원래 GPU 할당/반환을 재구성하지 않는다. 재부팅 제어 자체도
현재 GPU 소유권 재수용·모든 재실행 경로 차단·정상 측정 정산을 대신하지 않는다.
기존 Unknown/예약·hold·원장/Credit/호출 slot은 변경하지 않으며 모든 반환/정산 권한은 false다.

현재 구현은 로컬 실패/경쟁/재시작 시험과 실제 두 노드의 **실행 입력 읽기 검사**까지다.
실제 pilot 공급·단회 실행권 발행·reboot/서비스 중지·GPU 호출·사고 회계는 수행하지 않았다.
따라서 아래 명령/실행권의 존재를 실제 유지보수 수용으로 해석하지 않는다.

## 단회 경로와 내구 순서

| 단계 | 내구/현재 검사 | 할 수 없는 주장 |
| --- | --- | --- |
| 기존 Prepared | 원래 요청/장치/source·영향 SHA와 signed Before prefix | 실행 권한이나 종료 증명 아님 |
| 노드 Dispatch intent | 기존 단일 writer journal의 두 번째 기록을 먼저 commit | reboot 호출 완료 아님 |
| 중앙 consume | 같은 maintenance/node에 한 번만 불변 소비·감사·멱등 영수증 commit | 실제 OS 효과가 났다는 증거 아님 |
| 직전 check | 현재 관리자·원래 발행자·ticket·nonce·대상/CAS·60초 기한·철회 재검사 | GPU/예산 반환 권한 아님 |
| 고정 ELF 호출 | 보유 root ELF FD·원래 host snapshot·내구 경로·단조 기한 재검사 | exit0은 kernel 교체 완료 아님 |
| 기존 After | 같은 호스트/장치의 다른 실제 kernel boot를 원래 prefix로 관측 | 현재 driver 회수·최종 GPU 재수용은 별도 |

중앙 consume는 원래 maintenance ID/전체 SHA·영향 SHA·node UID·scope/journal/head·systemctl
SHA·현재 plan·actor와 기한을 고정한다. 기존 `serving_group_events`/operations/감사·tenant/
deployment/group/예약/source 잠금을 재사용하고 새 DB/table/회계기는 만들지 않았다.
자기 소비/철회 사건은 자기 plan을 무효화하지 않지만 실제 source·예약/hold·다른 실행 사건
변경은 여전히 거절한다. 소비/철회 actor도 후속 독립 심사의 기여자 분리 대상에 포함한다.

## 실행권과 응답 유실

실행권 원문은 무작위 32바이트의 URL-safe 값이며 **최초 commit 성공 응답에만** 전달한다.
중앙 사건·감사·멱등 기록에는 SHA만 저장한다. GET·같은 key replay·CLI 상태/철회는 원문을
반환하지 않는다. 성공 응답은 `Cache-Control: no-store`이며 입력 검증 오류도 기존 redaction을 쓴다.
평문 실행권은 노드 프로세스 메모리에만 있고 argv/env/journal/export/stdout에 넣지 않는다.

같은 key의 **불변 명령 영수증**은 멱등이지만 실행권 재전달은 멱등 replay의 일부가 아니다.
동시 요청 중 한 응답만 원문을 받고 다른 key의 재발행도 거절한다. 감사 실패는 모두 원복하고,
commit 응답을 잃은 뒤에는 새 실행권을 발급하지 않는다. 정확히 한 번의 하드웨어 완료를 주장하지 않는다.

노드 intent만 commit되고 중앙이 소비하지 않았다면 같은 원문으로 재개해 최초 소비를 할 수 있다.
중앙이 이미 소비했다면 원래 상태를 조회하고 자동 재호출하지 않는다. 이미 요청한 정상 reboot를
철회 API가 되돌리는 것도 아니다. 응답/권한을 잃은 사고는 기존 원문을 보존하고 운영자가 현재
노드·서비스/DB 영향과 승인 범위를 확인한 명시적 유지보수로 처리한 뒤 실제 After를 수집한다.
실행권 재구성, 새 journal/프로젝트/장치 별칭, timeout 예산 해제는 복구 방법이 아니다.

기한은 DB의 실제 clock을 UTC wire로 정규화한다. node check는 새 nonce·명령 SHA와
관측/만료 시각을 대조하고 왕복10초·clock skew2초를 제한한다. 중앙 잔여 시간에서 지연과
여유를 차감한 보수적인 단조 기한을 마지막 호출 직전에도 검사한다. token/transport/발행자/
source/plan 변경·철회/만료는 거절하며 만료가 예약이나 Credit을 반환하지 않는다.

## 제한된 노드 실행기

새 노드 모듈은 `python -m gpu_platform_agent.incident_reboot`다. root와 실제 PID1의
mount/PID/user namespace·root 일치, 원래 Before host snapshot이 필요하다. 기존 helper를
쓰는 경우 이미 승인된 자기 프로세스 namespace launcher로 이 조건을 갖춰야 한다.

journal은 `/var/lib/gpu-platform` 아래 원래 private directory여야 한다. 같은 디렉터리 FD의
f_type을 확인해 현재 지원 local persistent filesystem(ext 계열/XFS/Btrfs)만 허용한다.
`/tmp`, tmpfs/ramfs, helper overlay나 새 경로로의 journal 채택은 허용하지 않는다.
기존 signed journal의 EXTRA sync·원래 경로/단일 writer·전체 원문 검사를 유지한다.
실제 적용 시 `--key-file`은 해당 등록 source의 원래 내구 private key를 사용하고 원래 source
디렉터리를 보존해야 한다. 키의 유일한 복사본이 `/tmp`나 Memory stage에만 남은 상태에서는
진행하지 않는다. 이번 실제 읽기 검사에서는 키를 읽지 않았으므로 이 적용 조건을 검증했다고 주장하지 않는다.

실행 파일은 **고정 `/usr/bin/systemctl`** 하나다. 모든 경로 요소를 no-follow로 열고 root 소유·
일반 ELF·mode/nlink/전체 SHA를 기존 검증기로 검사한다. 보유한 같은 FD의 SHA/신원을 재검사한
뒤 `/proc/self/fd/N`으로 실행한다. caller executable/argv·shell·임의 unit·`--force`·GPU reset은 없다.
명령은 `--system --no-ask-password --no-block reboot`, 대기는 최대15초이며 stdout/stderr는 버린다.
깨끗한 env에 `SYSTEMCTL_SKIP_AUTO_KEXEC=1`/`SYSTEMCTL_SKIP_AUTO_SOFT_REBOOT=1`을 고정해
자동 kexec/soft-reboot 선택을 끈다. 노드 부팅/연결 실패 시 자동 reset이나 두 번째 reboot를 하지 않는다.

systemctl의 reboot 요청은 비동기 enqueue이며 반환이 실제 reboot 완료를 의미하지 않는다.
자동 kexec/soft-reboot와 위 환경 변수의 의미는 [systemd 공식 systemctl 문서](https://www.freedesktop.org/software/systemd/man/latest/systemctl.html#reboot)를 따른다.

## 공식 API/CLI

prefix는 `/api/v1/user-serving-deployments/{id}/incident/maintenance/reboot`다.

| 동작 | API | 공식 도구 |
| --- | --- | --- |
| 소비/최초 메모리 실행권 | POST prefix, If-Match·Idempotency-Key | 노드 모듈만 사용; gpuctl로 실행권을 출력하지 않음 |
| 원래 명령 조회 | GET `prefix/{node_uid}` | `gpuctl serving incident-reboot ID NODE_UID` |
| 직전 현재성 | POST `prefix:check` | 노드 모듈의 고정 origin/pinned-CA transport |
| 미래 실행권 철회 | POST `prefix:revoke`, CAS/key | `gpuctl serving incident-reboot-revoke ID INPUT --revision N --key KEY` |

노드 모듈 필수 인자는 `--directory`, `--binding`, `--key-file`, `--deployment-id`,
`--revision`, `--key`, `--reason`, `--systemctl-sha256`, `--server`, `--token-file`이다.
HTTPS는 기존 `--ca-file`/`--ca-sha256`, 필요한 경우 `--connect-address`를 사용한다.
기존 HTTP transport의 CAS header slot은 이 정규 UUID reboot 경로 하나에만 추가했고 source
등록/ingest·다른 경로의 제한은 유지한다. 현재 operator 자격이지 source ingest bearer가 아니다.

## 실제 입력과 유지보수 적용 조건

기존 helper/node/boot/API·현재 자격을 전후 확인하고 새 `filesystem_type` 함수만 메모리에서
실행했다. dispatch/_run 코드는 로드하지 않았다. 두 노드 `/usr/bin/systemctl`은 root 소유0755,
각각1,501,304/1,585,008바이트였고 보유 FD의 전체 ELF SHA를 검사했다.
`/var/lib/gpu-platform`의 f_type은 두 노드 모두61267(0xEF53)이다. 키/journal 접근·binary 실행·
source/DB 쓰기·GPU 호출·서비스 변경·reboot0이며 실제 실행권/OS 제어 수용은 아니다.

실제 적용 전에는 앞서 확인한 workstation1의 보존 pilot DB5/Longhorn volume10과 PDB,
Spark/워크스테이션2의 Rancher 배치 영향을 다뤄야 한다. workstation2 control-plane/etcd를
보존하고 GPU 노드를 동시에 중단하지 않는다. 이 증분의 정상 reboot backend가 영향 계획 SHA
하나만으로 새 서비스 중단을 승인하거나 과거 pilot을 없애는 것은 아니다.

## 검증과 증거 수준

[최종 검증 기록](../evidence/incident-reboot-control-2026-11-04.json).
관련7전체파일은 고유 **180수집/실행/통과**·신규43·실패/오류/skip/중복0이다.
처음180건의 pytest는 통과했지만 자동 파라미터 ID의 무작위 UUID 때문에 수집/JUnit 감사가
한 건 불일치했다. ID 메타데이터 한 줄만 고정하고 그 TEST 전체43건을 재실행했다.
제품10파일과 다른 TEST6파일의 SHA 불변을 증명해 기존137건만 유지·이전 같은 파일43건은
제외했다. 두 배치 실제 실행223을 고유 통과 수로 더하지 않았다. 수집/JUnit 정확 ID와
전후17 SHA를 감사했으며 Ruff/format11·mypy10을 통과했다.

전체 **35,172수집만/전수 실행·통과0**이다. 이전35,129 ID와 신규43 ID를 대조했고
다른 소스의 과거 전체 통과는 현재 통과에 더하지 않았다. 네이티브 시험의 실제 `_run`은
항상 대체했고 보유 ELF fixture도 `/usr/bin/true`라 실제 systemctl/reboot를 호출하지 않았다.
새 `/tmp` PostgreSQL에서 소비 경쟁·감사 rollback/commit 응답 유실·재시작·권한/source/장치/
기한/철회·최종 nonce/시계/transport 변경·HTTP 비밀 비노출을 검증했다.

실제 두 노드 읽기는 원래 reader가 전후 current snapshot 동일을 assert한 뒤 성공 terminal을
남겼다. 사후 snapshot의 별도 파일은 저장하지 않았으므로 개별 전후 원문 쌍을 보존했다고
주장하지 않는다. 실행 입력 읽기는 실행권 발행·정상 재부팅 수용·내구 key의 부팅 후 복구
가능성을 검증하지 않는다. 원래92 SHA쌍·SQL001..067/lock·원본11/동결45를 대조했고
보존35DB 비기동·잔여 임시PG0을 확인했다.

## 다음 필수 작업

현재 admission quarantine·구세대 재실행 거절과 driver/runtime 장치 소유권 재수용을 연결하고,
독립 최종 심사·기존 중앙 운영 부담/hold·quota 원자 사고 처리를 완성한다. 필요한 공급·보존 DB/
원문 백업/복구 준비를 묶어 같은 장치 실제 사고 복구를 수용한 뒤 새 사용자 GPU의 비영 정상
정산/다중노드 → 동일 설치 P2 → P3/RC로 진행한다. 커널 전환이나 exit0만으로 정산하지 않는다.
