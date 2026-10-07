# v0.427 — 원래 GPU host 실행의 명시적 기동 경로

기준 `df76d39665f8587c43c69faf0e6fb69e6ebbaecc`/schema062.
[현재 상태](status.md)/[남은 티켓](../handoff/sol-development/04-remaining-work.md).
[검증](../evidence/runtime-gpu-host-execution-v0427-2026-10-08.json).

## 기존 동작과 새 실행 경로의 구분

기존 `--inspect/--serve PRIVATE_FILE`은 v1/v2와 131,072바이트 한도를 유지한다.
실행 경로는 `--inspect-execution/--serve-execution PRIVATE_FILE`로 명시한다.
v3 `gpu-platform-original-gpu-host-startup/v3`만 받으며 private JSON 한도는 1MiB다.
명령과 profile이 다른 경우 host I/O 전에 거절한다. inspect는 기존 S1 read-only 상태만 읽고 source를 열지 않는다.
v3는 기존 journal/manager/daemon/link_pin과 execution을 포함한다. rootful-cni-v1 daemon이 필요하며
RPC와 CNI 경로는 같은 prefix의 `/state/containerd.sock`, `/state/netns`여야 한다.
이는 글로벌 런타임 변경이나 임의 kubelet 요청 채택이 아니다.

## 닫힌 실행 선언과 자격 분리

`gpu-platform-original-gpu-host-execution/v1`의 필드는 다음과 같다.

- profile, binding, allocation_plan, start_before: 실제 binding과 CID 이전의 기존 GPU intent plan.
- source: v426의 원래 등록/키/pin/session/기존 SQLite/transport 선언.
- permission: 같은 중앙 origin/CA의 **별도 현재 운영자 token_file**을 쓰는 transport 선언.
- kubernetes: fixed HTTPS origin/CA hash/token_file 및 binding과 같은 cluster/namespace UID.
- native: 기존 binary/hash/root/pin/CRINativeOptions/anchor hash.
- sandbox: 승인된 OCI archive/reference, 자원, 독립 numeric user, journal/key/options, 기존 service layout.
- gpu: application archive, runtime environment, 기존 GPUMap, 승인 mounts, journal/key/options/layout.
- network: 같은 CNI directory와 기존 parent pin. 실제 CNI mount 신원은 기존 객체가 다시 검사한다.
- caller: 기존 shim/executable hash, namespace tuple, native argv prefix.
- rpc: 기존 daemon socket/parent pin, pod_name, 승인된 Sandbox request 및 Create template 원문과 hash/timeout.
- protected_majors: 기존 boundary 정책. level2 parent inode는 SAME 실제 host group handle에서 얻는다.

정확한 field set/타입/한도/UUID/hash/경로/pin·binding/plan/namespace/map·CRI wire를 canonical JSON으로
분리해 writable S1 전에 검사한다. callback/opener/module/current/clock·inline token·fake CID/target/grant는 받지 않는다.
기존 GPUSpec의 pure mount privilege 검사를 추출해 기동 전과 final spec에 동일하게 적용한다.
허용 mount 선언조차 incoming OCI path, credential/socket 노출 또는 현재 장치 권한의 증명이 아니다.
실제 archive/키/CA/options/원래 서비스·OS 신원 등은 해당 기존 구체 객체가 추가로 검증한다.
완전한 native 효과의 유효성을 pure decoder만으로 수용했다고 표시하지 않는다.

source ingest 자격을 runtime permission 자격으로 재사용하지 않는다. token_file과 읽은 token이 서로 달라야 한다.
같은 AuthorityRemote 라이브러리를 별도 인스턴스로 재사용하며 기존 RuntimePermissionRemote의 현재 중앙 nonce/권한
검사를 그대로 적용한다. 파일 또는 hash가 존재한다는 사실은 현재 운영자 권한이 아니다.

## 원래 객체와 단일 시도

기동은 원래 runtime을 먼저 bind해 constructor의 후속 I/O 실패에서도 부분 frame을 보존한다.
기존 source와 검증된 sandbox archive를 연 뒤 SAME runtime.start에 기존 admission/S1 입력을 공급한다.
같은 original owner의 sandbox lease·preparation·CNI·service와 GPU plan lease/native inputs/service를 구성한다.
원래 source.head_inputs를 GPU native final OCI/signed bootstrap에 공급하고 기존 first claim/publisher 경로를 재사용한다.
별도 allocation/fence/release/usage/원장/Credit 엔진은 없다.

한 설치 시도를 I/O 전에 latch하고 GPU service install→두 worker start→원래 SandboxRPC→CreateRPC→StartRPC로 연결한다.
active original RPC lease와 원래 private socket/parent pin을 사용하며 transport/destination을 중간에 바꾸지 않는다.
Create template은 승인된 전체 canonical request에서 아직 생산되지 않은 sandbox CID 필드만 비어 있다.
원래 Sandbox 응답의 CID로 그 routing 필드만 채우고 기존 create_request validator를 다시 적용한다.
나머지 원문이 변하지 않았는지 역검사한다. image/program은 기존 중앙·OCI 검사를 별도로 통과해야 한다.

반환된 객체는 다음 I/O 전에 frame에 보존하고 identity table로 대체를 검출한다.
실패한 기존 constructor의 부분 설치는 그 기존 owner의 보존/close 계약을 따른다.
중복 start는 첫 성공을 poison하지 않고 거절한다. 부분 실패/응답 유실은 failed로 남기며 재기동·RPC replay로 덮지 않는다.
current는 원래 runtime/source/image/service와 살아 있는 worker·오류 상태를 다시 확인한다.
명시적 restart_workers는 **동일 service/lease/FD/records**의 worker만 drain/restart하며 세 RPC를 다시 보내지 않는다.
닫기는 accepted frame 시도를 drain한 뒤 service/RPC/CNI/source의 metadata만 닫는다. unlink/native kill/물리 반환은 없다.
원래 runtime의 Owned stop/Unknown 보존 규칙은 별도이며 source/admission의 새 positive 검사로 Owned cleanup을 막지 않는다.
whole-owner 복구는 기존 signed custody 경로의 대상이며 이 최초 실행 frame으로 대체하지 않는다.

## 검증 수준과 실제 실행의 다음 조건

새 decoder/wire/CLI/lifecycle 시험, /tmp의 실제 기존 SQLite·이미지 원문·credential 파일과 별도 transport를 시험한다.
privileged host·중앙·서비스·RPC coordinator 양성은 명시 TEST 포트이며 구체 기존 서비스/RPC/native 관련 회귀와 구분한다.
실패/32-way 경쟁/원래 객체 유지/응답 유실 후 no replay/동일 worker 재시작/시도 drain을 포함한다.
회귀 실행 수와 전체 수집 전용 수·설치 prefix 및 원래 Popen/JUnit은 위 검증 자료에 기록한다.

이번 실제 pilot 확인은 읽기 전용 scope/node UID·boot/helper/기존 API350/system namespace/LWS metadata다.
host exec·resource/host mutation·GPU/native 실행·제품 API/managed DB·정산 수용은 아니다.
마지막 node capsule416과 v418 Unknown은 이번 fresh 실행 수용으로 표시하지 않는다.

다음 P1-O3는 승인된 동일 pilot에서 current host/runtime/image/config·operator/source 자격·retained S1/first custody 및
live source identity를 실제 선언과 대조하고 이 명시적 CLI에 연결하는 것이다.
기존 live7을 legacy8 Known으로 채우거나 source/key/journal을 새로 만들어 과거 Unknown을 우회하지 않는다.
동일 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact platform-parent 승인은 재요청하지 않는다.
CNI NET_ADMIN/NET_RAW는 기존 별도 명시 승인과 대조하며 SYS_ADMIN에서 추정하지 않는다.
실제 적용 직전에 대상·권한·UID/boot/경로와 영향 범위를 재확인한다.
이어 actual GPU/whole-owner 소실/독립 fence/전체 반환/기존 중앙 적격 비영 정산/지원 멀티노드 → same P2→P3/RC·최종 전체 회귀다.
첫 배포판은 미완료다. v419 최초 pre-builder 거절 원인은 여전히 미확정이다.

## 최종 실행 기록

고정 source1,305·관련22파일 source **776 수집/실행/통과**·698.158초와 새 offline7제품31의존성 prefix
동일 **776 수집/실행/통과**·697.590초·신규110 양쪽 통과다. 양쪽 raw 사례 ID가 같고 원래4 Popen씩 모두 terminal/JUnit·실패/오류/skip0이다.
630payload·제품 module387 새 prefix·Ruff/format1,141/mypy554·보호63/11/45/native62/history·직전 private152 참조 항목 대조가 통과했다.
TEST dependency-site/peer repo import는 남으며 all-child wheel-only 사용자 여정은 아니다. 별도 -I import는 bridge 없이 통과했다.
전체451파일 **11,416은 수집만**·전체 회귀 실행/통과0·공식 offline API/CLI/worker 사용자 여정 재실행0이다.
초기771 중770·help 호환성1 실패와 타입/fixture/편집 진단을 보존하며 최종 수에 합산하지 않는다.
초기 원래4 Popen 모두 종료 뒤 help 문구·타입을 교정하고 worker 실패5 사례를 보강해 최종 소스/설치본을 다시 검증했다.
신규110 raw ID 및 양쪽776 raw ID가 같다. 초기 예비 시험/유형 진단과 JUnit/원문을 보존했다.
새 coordinator/CLI 양성은 명시 TEST 포트며 실제 GPU/native·권위/반환·정산 수용은 아니다.
실제 /tmp 기존 source/이미지 검사와 기존 구체 Go/service/RPC/API·새 /tmp PostgreSQL 회귀를 구분한다.
이번 실제 scope의 subject·두 node UID/boot/Ready·API350가 일치했고 actual resource/host mutation·host exec·제품 API/managed DB 접촉0이다.
