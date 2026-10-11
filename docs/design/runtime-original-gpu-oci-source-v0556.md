# v0.556 — 원래 GPU 생성 전 Python producer/source 연결

기준 `60e3e2fcd77e1e7e8788287c1733406819a9e6a1` / DB schema062. [검증](../evidence/runtime-original-gpu-oci-source-v0556-2026-10-11.json). P1-O3의 Python 생성 전 source/creator 계약·구현 증분이다. **원래 Go/containerd GPU 생성부의 소비 연결과 실제 GPU 실행 수용은 아직 미완료**다. 이 상태를 실제 group 생성·60초 사용자 실행의 시작 조건으로 삼지 않는다.

## 원래 객체와 권한 경계

`OriginalGPUHostExecution._prepare`가 자기 원래 GPU plan lease·sandbox preparation/CNI·독립 검증 application archive에 `OriginalGPUOCIApproval`을 연결한다. 서비스와 assembly는 그 typed 객체와 같은 lease를 검사하며 기존 `OriginalDaemonMemberPlan`에 전달한다. 일반 JSON/scalar reference나 사용자 callback으로 객체를 만들거나 whole-owner 재시작을 채택하지 않는다.

새 producer는 원래 execution current, 현재 진행 중인 동일 `OriginalGPUCreateRPC`, 원래 full Create 요청 SHA와 sandbox/템플릿 bytes, 원래 accepted CPU sandbox CNI 원문과 경로, 이미지 descriptor/config 및 numeric user를 대조한다. 같은 실제 Pod의 전후 projection과 기존 `validate_requests`를 확인한다. 같은 중앙 `prepare_program`·현재 Secret/environment 경로와 독립 mapping/mount/deadline으로 v555 공통 renderer를 호출한다. OCI에서 policy를 추출하거나 CDI hook·추가 장치/GID·임의 환경변수를 승인하지 않는다. 생략 가능한 OCI image `config`는 빈 기본 설정으로 해석하되 잘못된 타입은 거절한다.

여기서 만든 `RuntimeTarget`은 **생성 전 metadata**다. GPU lease의 `_bound`/execution target을 설정하거나 member builder·store·source worker·native·allocation/fence를 실행하지 않는다. callback은 기존 plan target의 creation lease를 사용한다. 원래 store receipt 이후 `bind_original`과 기존 central/graph/member builder가 그대로 실행 대상 연결을 담당한다.

## 기존 채널·최초 시도·발행

기존 enrollment v1의 `original-oci` operation 및 v2 client record를 재사용한다. GPU record의 `member_sha256`은 원래 pre-CID GPU plan lease reference이며 CPU source/기존 v1 record의 의미는 바꾸지 않는다. GPU query에는 `original_network`, `original_image`, `original_user`, `original_create: {request_sha256}`를 모두 요구한다. CPU query는 `original_create`를 거절한다. record SHA나 응답 ACK는 native/fence 권한이 아니다.

plan은 mutex 아래 **producer I/O 전에** 단 하나의 CID·입력 bytes·최초 시도 latch를 보존한다. 같은 CID/입력만 현재성 재검사와 동일 원문 재생성 후 재전송할 수 있다. 실패한 첫 renderer는 다시 만들지 않고, 다른 CID·입력·현재성 상실·상속 process·store 이후 생성 요청은 거절한다. callback 원문은 기존 bounded packet에 맞춰 32KiB 이하이며 새 listener/key/journal/profile/회계기가 없다.

store 이후 같은 CID의 생성 전 SHA를 assembly의 기존 `expected_spec_sha256`에 전달한다. 기존에 명시된 SHA가 있다면 일치해야 하며 덮어쓰지 않는다. 같은 실제 shim이 쓴 원문의 전체 `GPUSpec`, program, Secret/environment, 이미지/rootfs, mount/CNI/deadline/native/central 검사는 기존 handoff에 남는다. 원문을 store 이후 수정·정규화하지 않는다. old bound/readonly/Owned의 생성·복구·정리 조건은 추가하지 않는다.

## 시험과 검증 수준

신규 41 case는 같은 bytes/current 재전송, CID/network/image/user/Create 불일치, 원래 활성 Create/소유자/current/lease 상실, 실패 latch, 32 경쟁, 보존 metadata 변조, 실제 fork의 상속 mutex 진입 전 거절, 새 프로세스의 scalar reference 채택 거절, store 이후 SHA/기존 선언 불일치, 실제 로컬 seqpacket/kernel-peer 응답 유실과 닫힌 packet/FD 거절을 다룬다. 원래 execution·lease·central·Pod/native 포트는 명시적 TEST fixture다. 실제 로컬 framing/peer/fork는 실제 cluster/creator/native/GPU 권한 수용이 아니다.

기존 실행 단계 unit fixture에 새 producer를 TEST 포트로 명시하고 그 객체가 동일 frame/service로 전달됨을 확인한다. 원래 구체적 GPU/CPU service·assembly·source·creator lease·CRI/전체 spec 회귀는 별도로 함께 실행한다. 최종 소스 관련 수집/JUnit case의 정확한 일치와 전체 수집만의 결과는 검증 JSON에 기록한다. 초기 fixture/중간 source-drift 실패와 집중 통과는 보존하며 최종 성공 수에 합산하지 않는다.

실제 cluster/API TLS/host 읽기·설치·source CAS·새 group/예약·native/CNI/BPF/GPU 효과는 이번 증분에서 0이다. image523/host550/payload703·AMD source10/ARM source1은 이전 증거를 이어온 상태이지 이번 fresh current 수용이 아니다. 개발 payload705는 미설치이며 새 Go build도 없다. 보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제는 없다. 로컬 DB는 새 `/tmp` fixture만 허용하고 자체 PostgreSQL 잔존을 검사한다.

## 다음 필수 개발·시험

다음 P1-O3는 **원래 Go/containerd GPU 생성 전 소비 연결**이다. 원래 full Create protobuf digest, 현재 SandboxStore·image/config/CNI·numeric user에서 기존 pinned source에 조회하고, 원래 OCI bytes를 store 입력으로 그대로 연결해야 한다. CPU producer를 GPU에 재사용하거나 기본 CDI OCI를 store 이후 고쳐 쓰지 않는다. NRI adjustment가 승인 원문을 바꾸면 store 전에 거절해야 하며 부분 실패·응답 유실·재시작 시 원래 시도/원문을 보존해야 한다. 동결 native70/기존 Go manifests를 수정하지 않는 고정 upstream overlay·AMD/ARM paired build와 실제 SpecOpts/transport 시험을 수행한다.

호환성을 확보한 한 묶음만 coherent 공급/source current에 연결한다. 완료 archive/CNI/키/source FIRST를 반복하지 않는다. 효과 직전 현재 권한/scope/UID/boot/source/영향을 승인과 대조한 뒤 실제 retained first whole/Owned·조건부 원복→GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 중앙 정산/다중 노드를 수용한다. 이어 동일 설치 P2 공식 사용자/복구, P3 운영/runbook·RC/최종 전수다. 같은 승인 재질의·scope 연장·선택 기능 추가는 없다. **첫 팀 사용 배포판은 미완료다.**
