# v0.554 — 최초 사용자 OCI namespace 생성·독립 ABI 사전 검증

기준 `6fbcddd` / v0.553 / DB schema062. [현재 상태](status.md), [검증](../evidence/runtime-original-application-namespaces-v0554-2026-10-11.json), [이전 실제 준비](runtime-arm-source-original-preparation-v0553.md), [공식 compiler](runtime-member-offline-compiler-v0550.md)를 잇는 P1-O3 증분이다. 최초 배포판 종료 조건은 축소하지 않는다.

## 실제 입력과 원인

같은 승인 두 노드에서 원래 process3(DCGM exporter/device plugin/persistenced), 원래 typed PID1 stream의 unit6 속성, kernel/process/cgroup/device FD, 현재 namespace/Pod/container/DaemonSet 신원, driver·CUDA/NVML/runc/systemd/anchor ELF·GPUMap을 읽었다. AMD610.43.02/ARM580.95.05, 보호 major 각각195/235/238 및195/500/503, 현재 CDI 파일3/4, 최신 host manifest/payload703을 대조했다. `/proc/PID/exe`의 container 내부 경로를 host filesystem에서 resolve해 누락한 부분 결과는 수용하지 않았다. PID metadata readlink는 role 후보 식별만 하고 실제 original ELF FD/incarnation/current Pod/container/cgroup이 연결을 검증한다.

고정 containerd v2.2.3 `internal/cri/opts/spec_opts.go:WithPodNamespaces`는 `/proc/sandboxPID/ns/net,ipc,uts`를 작성한다. 기존 GPUSpec은 private IPC/UTS와 원래 held CNI 경로를 요구한다. 따라서 독립 입력을 더 채우는 것만으로 이 namespace 불일치는 해결되지 않는다. 이번 판정은 실제 고정 소스와 actual host metadata의 호환성 분석이며 실제 사용자 Create/OCI/native 실행 증거가 아니다.

## 기존 계약을 만족하는 최초 생성

`scripts/build_runtime_daemon_overlay.py:transform_application_namespaces`는 pinned original `container_create.go`의 SHA256 `5b66a3281fbbf6d43891872146f4f7d9539d9576fd7f2c77777ec9a9370708ea`를 요구한다. creator-custody overlay에서만 최초 `runtimeSpec` 호출 전에 `application_namespaces.go.tmpl`의 fixed SpecOpts를 넣는다. 일반 runtime은 nil opts로 기존 upstream 생성이 동일하다. 전용 runtime만 Linux·두 opaque의 POD net/IPC·CONTAINER PID·빈 target·nil/NODE userns(no UID/GID mapping)을 요구한다. host/target/shared PID·userns opt-in은 거절하며 override하지 않는다.

application은 단일 engine이고 private IPC/UTS를 사용한다. 원래 CRI sandbox metadata의 `NetNSPath`를 network 경로로 사용한다. 이 path는 아직 권위가 아니며 기존 original CNI/동일 accepted sandbox↔application store graph/GPUSpec/current/native가 효과 전에 재검사한다. 새 setter, `/proc` PID 탐색, incoming OCI template, source/fence 권위, allocator/accountant를 만들지 않는다. stored spec/received fullwire/S1 bytes는 재작성하지 않는다.

`runtime_application_namespaces.py`는 새 unbound `runtime_member_compile`에서 독립 Run/Create opaque 두 개를 순수 검사한다. Linux namespace_options를 명시해야 하며 위 fixed ABI와 일치해야 한다. 입력·네 빈 slot의 원본·permission·CAS·full opaque/CRI/graph·원래 source/head/ACK/current는 유지한다. old signed bound/readonly/Owned 경로에는 새 조건을 삽입하지 않는다. compiler TEST 입력도 같은 명시적 PID1로 고쳤으며 이를 실제 사용자 실행으로 표시하지 않는다.

두 generated 파일·original pin·template SHA extension은 모두 있거나 모두 없어야 한다. 부분 extension·원문 drift·새 파일을 둔 채 marker를 제거하는 downgrade는 compile 전에 거절한다. 실제 이전 immutable overlay에는 새 파일/extension이 없고 그대로 읽을 수 있다. native70/원래 Go manifests는 수정하지 않는다.

## 실행한 시험과 보존

신규45 포함 관련17파일792 수집/실행/통과·실패/오류/skip0·경고2·254.56초다. host/target/userns/잘못된 wire/원래 producer source drift/extension 부분·drop/downgrade/이전 overlay·32 순수 경쟁·새 Go 프로세스2를 시험했다. 각 Go 프로세스27 case는 실제 upstream SpecOpts를 메모리 spec에 적용하며 kernel setns/GPU 효과는 없다. Python792에 중복 합산하지 않는다. 기존 opaque/compiler/metadata/member/current/native/S1/cgroup/device/installer 회귀와 고유 case/JUnit exact를 함께 검증했다. 전체565파일16,034는 수집만 했고 전수 실행0이다.

동일 source1509 중 기존4 변경/신규5·다른 기존1500은 불변, package payload704다. 고정 upstream1409 원문·copy를 전후 대조하고 AMD/ARM daemon/shim/frontend ELF6을 실제 offline 컴파일했다. 이 빌드와 진단을 cluster native/first whole/GPU/반환/정산 수용으로 해석하지 않는다. 새 /tmp fixture 종료·자체 PostgreSQL 잔존0·보존35DB/수동 SQL 접촉0·SQL001..062/uv.lock·원본11·동결45·native70·직전22증거/private2870·signed history를 보존했다.

실패도 보존한다. 최초 container name 오류는 host 전, tuple/list contract 실패는 진단 FD close 후, host resolve 때문에 누락한 부분 capture는 수용0이다. 두 complete host terminal0 뒤 O_EXCL configz 중복 aggregate 실패는 원문을 덮어쓰지 않고 독립 current closure로 대조했다. 초기 TEST overlay count8→10 기대 실패1/58 통과와 focused67/ABI-focused110은 최종792에 합산0이다. 잘못된 두 시험명은 collection exit4/실행0이다. Go overlay가 GOMODCACHE 안에 있을 때의 거절과 별도 기존 cache miss(GOPROXY off), 진단 empty JSON parse·개발 YAML import 실패를 보존했다. 원본 캐시 밖 새 /tmp source copy와 원래 dependency cache로 offline 빌드했으며 uv.lock/Go manifests 변경·네트워크 다운로드0이다. 기존 system YAML parser는 private metadata 분석에만 사용·제품 의존성/uv.lock 변경0이다.

## 현재 실제 수용 수준·다음 티켓

동일 subject/node UID·boot/helper/configz/현재 Pod·DS binding·제품4 UID/spec/Ready·Secret/API·DB Pod 전후 동일이다. 원래 manager/프로세스 FD는 읽기 후 닫혔으며 native owner lease가 아니다. 새 자원/host write/source CAS/kubelet signal/CNI 실행/daemon/BPF/GPU/group/예약0이다. 기존 제품 image523/host550 payload703 그대로이고 이번 source10/1 TLS current를 새로 수용한 기록은 아니다. scope 만료 `2026-10-11T15:08:20.940314Z`·연장0이다. 공식 TLS API/CLI 사용자 Draft/placement/scope/policy/Credit 읽기는 진단이지 실행/정산이 아니다.

실제 CDI metadata는 선택 GPU에도 hook과 uvm-tools/modeset/graphics 등의 추가 device, 추가 GID/env를 갖고 있다. 기존 GPUSpec은 이를 허용하지 않는다. 이 별도 호환성 미완료를 namespace 해결로 덮지 않는다. P1-O3 다음은 독립적인 CUDA/CDI 최초 producer 경로를 닫아 실제 공급·source current를 한 묶음으로 연결한 뒤, 실제 group/Pod selector와 하나의 retained original manager/primary/kubelet first whole/Owned·조건부 원복을 실행하는 것이다. 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 usage/release·원장/Credit·다중 노드가 필수다. 이어 같은 설치 P2 사용자/복구→P3 운영/runbook/RC/전수 시험이다. arbitrary hook/graphics 권한 허용, fixture/GET/Pod 종료의 권위 해석, Unknown/Credit/slot 해제, 완료한 CNI/key/archive/source FIRST 재실행, 선택 기능 추가나 종료 조건 축소는 하지 않는다. 첫 배포판은 미완료다.
