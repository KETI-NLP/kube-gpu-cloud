# v0.557 — 원래 Go/containerd GPU 생성 전 원문 소비 연결

기준 `3755ac4` / DB schema062. [검증](../evidence/runtime-original-gpu-oci-consumer-v0557-2026-10-11.json). v556 Python source를 **원래 생성 전 Go 소비부까지 로컬 연결**한다. 실제 cluster/creator/native/GPU·물리 반환·중앙 비영 정산·다중 노드 수용은 아직 미완료다. offline ELF나 TEST store를 실제 권위로 표시하지 않는다.

## 동일 Create·source·원문

공식 overlay 생성기의 `gpu_producer=True`/`--original-gpu-producer`는 creator custody와 CPU sandbox producer를 모두 요구한다. 기존 v5 build profile에 닫힌 all-or-none 확장을 추가하며, 오래된 immutable overlay의 읽기/빌드는 유지한다. 일반 runtime의 기본 spec·NRI·cleanup 경로와 CPU source는 유지한다. 동결 native70이나 원래 Go manifests를 수정하지 않고 고정 upstream과 별도 generated Go 파일에만 overlay한다.

실제 `CreateContainer`는 원래 full protobuf를 unknown fields·deterministic map을 포함하여 mount 변형·name reserve 전에 보존한다. checkpoint/restore를 GPU 생성으로 채택하지 않는다. 같은 실제 SandboxStore의 CNI receipt/record digest, image descriptor/config digest·architecture, application numeric UID/GID, 원래 request SHA를 기존 installer-pinned enrollment에 전송한다. CPU image command나 기본 CDI의 장치/hook/GID/env를 GPU 승인 입력으로 재사용하지 않는다. 독립 Python producer가 현재 Pod·Create·lease·중앙 program/환경·정책을 다시 검사한다.

응답 OCI는 원래 bytes로 보존한다. typed Spec은 상태/메타데이터용 detached view이며 store 입력으로 재직렬화하지 않는다. snapshot 생성 전에 runtime/options/role/CID/sandbox/current를 대조하고 exact raw Any를 설정한다. 기존 NRI adjustment 후 byte/type drift를 거절하며 원문으로 고쳐 쓰지 않는다. snapshot 이후 store 직전에도 같은 bytes와 현재성을 검사한다. 전용 경로는 기본 spec/platform CDI opts 및 resolved Secret OCI의 debug 출력으로 우회하지 않는다. store 이후 기존 전체 GPUSpec/이미지/rootfs/중앙/native/OS/accepted receipt 심사는 그대로 필요하다.

같은 pinned 연결을 fetch→install→NRI 이후/snapshot 이전→snapshot 이후/store 이전의 네 번 검사 동안 유지한다. 기존 Python listener scheduler의 전용 GPU 처리만 동일 query digest의 최대 네 packet을 허용하고, 매번 kernel peer·원래 record·plan·현재 Create·producer를 재검사한다. 다른 query·FD·caller/current loss는 거절한다. CPU/일반 one-packet 처리와 direct `handle` 계약은 유지한다. 응답 유실·소유자 재시작 뒤 fresh Create/record adoption은 없다. 닫는 것은 이 bounded metadata 연결/held peer FD뿐이며 store/native 자원·예약·Credit·slot 반환이 아니다.

## 불확실한 생성 보존

전용 원래 생성은 실패 시 name·IO·directory·NRI/store·snapshot cleanup으로 재실행 가능한 새 상태를 만들지 않는다. 같은 원래 source의 최초 시도/원문 latch도 유지한다. backend snapshot/store의 불확실한 효과를 기본 24시간 lease 만료로 버리지 않도록 기존 containerd GC resource lease를 expiration 없이 사용한다. 실제 76자 identifier 규칙 안의 `gp-oci-<원래 CID>`이며 기존 lease를 adopt하거나 덮어쓰지 않는다. 잘못된 context/namespace/CID·이미 존재하는 context lease·backend 실패에는 사용 가능한 context/release fallback을 제공하지 않는다.

GC lease는 snapshot/content 보존용 기존 containerd 수명 경로이며 새로운 GPU allocation/fence/반환·회계 권위나 journal이 아니다. 실패/불확실성에는 보존하며, 성공한 store reference 뒤 원래 생성 경로가 명시적으로 해제한다. 실패 lease를 timeout/임의 SQL로 정리하거나 central Unknown을 해제하지 않는다. lease 해제 실패도 성공처럼 숨기지 않고 원래 불확실 상태로 남긴다. 실제 불확실 snapshot/store의 운영 복구·적격 GPU 반환 수용은 아직 별도 실제 증거가 필요하다.

## 시험 수준과 현재 설치

신규 Python 19 case는 고정 upstream/옵션 순서·mixed extension·실제 Go/Python kernel peer·네 번 current·source/동일 원문 상실·NRI/store drift를 다룬다. 별도 Go 새 case event 103(원문/실제 Client.NewContainer 옵션 46×새 프로세스2, full Create protobuf/GC lease API 11)을 Python 통과 수에 합산하지 않는다. original store/snapshot/central/native는 명시적 TEST 포트다. 실제 client 옵션과 peer/framing을 실행한 것이 실제 containerd snapshot/daemon·GPU 또는 allocation/fence 수용은 아니다. 기존 CPU·creator·listener·namespace 회귀와 최종 collection/JUnit/source 대조 결과는 검증 JSON에 기록한다.

고정 source의 AMD64/ARM64 daemon/shim/frontend ELF6은 offline paired build다. 원래 upstream 1409 전후·SQL001..062/uv.lock·원본11/동결45/native70/서명 이력/직전 private3129를 보존한다. 초기 compile·cache 내부 overlay·TEST executable mode·lease backend 반환 실패, identifier 보정 전 회귀/빌드를 별도로 보존하며 최종 성공에 합산하지 않는다.

이번 fresh cluster/API TLS/host 읽기·설치/source CAS·group/예약·kubelet signal·native/CNI/BPF/GPU 효과0이다. image523/host550 payload703·AMD source10/ARM source1은 이전 설치 증거이며 이번 fresh current 수용이 아니다. 개발 payload705와 새 ELF는 아직 미설치다. 보존35DB 시작/migrate·수동 SQL·Unknown/Credit/slot 강제 해제0이며 중앙 usage/release·원장·Credit는 그대로다.

## 다음 필수 개발·실제 시험

P1-O3: 위 호환 source/pair/payload 한 묶음을 공식 offline 공급에 연결하고 같은 source의 material CAS/current를 한 번 갱신한다. 완료 archive/CNI/키/source FIRST는 반복하지 않는다. 효과 직전 현재 scope·권한/영향·node/namespace UID·boot·source·원래 manager/primary/kubelet를 기존 승인과 대조한다. retained first whole/Owned·조건부 원복→실제 CUDA·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 중앙 정산/다중 노드→같은 설치 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수다. 불확실성·404·Pod 종료·관측 누락·TEST/ACK를 반환/fence로 해석하지 않는다. scope 연장·같은 승인 재질의·선택 기능 추가0·첫 팀 사용 배포판 미완료다.
