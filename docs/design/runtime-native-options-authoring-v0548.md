# v0.548 — 기존 native 옵션의 독립 작성 경로

기준 `b6773c4` / v0.547 / schema062. [현재 상태](status.md), [최종 증거](../evidence/runtime-native-options-authoring-v0548-2026-10-11.json), 기존 [CDI 검증](runtime-cdi-create-policy-v0547.md), [ARM 실행 입력](runtime-arm-native-input-preparation-v0546.md)을 잇는다. 첫 native 실행에 필요한 기존 sandbox/gpu.options_base64를 수작업 protobuf로 발명하지 않고 작성하도록 연결했다. 새 profile·journal·source·회계기·실행 권위는 없다.

## 계약과 구현

`runtime_cri_options.native_options(binary, cri)`는 독립 설치자의 BinaryName과 기존 CRINativeOptions만 받는다. 경로/type/flag/크기를 재검사하고 표준 protobuf writer로 containerd.runc.v1.Options의 기존 필드1(no_pivot_root), 2(no_new_keyring), 6(binary_name), 7(root)만 deterministic 직렬화한다. 그 외 upstream 필드는 기본값이며 SystemdCgroup/IoUid/IoGid/restore/task endpoint/shim cgroup 등을 소급 승인하지 않는다. 별도의 Any나 native Task/Create 전체를 작성하지 않는다. 기존 delete_force/kill_all은 CRI routing 정책으로 그대로 유지하며 Options 필드로 잘못 넣지 않는다.

`runtime_daemon_process.runtime_handler_options(raw, prefix, handler)`는 기존 runtime_handler_config의 exact handler/backend/options 검사를 먼저 적용하고 같은 prefix의 옵션만 작성한다. 다른 config·기본 runc·systemd-cgroup·unknown option·일치하지 않는 handler/prefix는 기존 검사로 거절한다. config는 이미 독립 승인된 설치 입력이어야 하며 미래 incoming request·Pod/CID/임의 옵션을 정책으로 채택하지 않는다. 파일/socket/RPC/host 쓰기0·전역 descriptor/cache0이다.

기존 sandbox/gpu.options_base64로 넣는 옵션 payload이다. 기존 daemon-supply의 Go proto.Unmarshal→OriginalCreatePolicy→ValidateOriginalPolicy와 original compiler/full options equality→원래 native hook/S1/lease/current/최종 OCI 검사를 그대로 사용한다. writer 결과·성공 hash는 native 준비 완료나 GPU allocation/fence/물리 반환 권위가 아니다. 중앙 usage/release·원장·Credit·CAS/멱등성/불변 이력/원자 감사 경계를 변경하지 않는다. 새 read/Owned/cleanup 조건도 없다.

## 실제 입력과 증거 수준

기존 승인 RO helper와 protected Rancher config로 workstation1(AMD64)·spark-6bd6(ARM64)의 기존 host544 prefix를 읽었다. 이전 공급의 original prefix pin/manifest SHA를 보존 증거에서 먼저 검증하고 실제 boot·manifest/config의 원래 inode/full SHA·containerd/shim/frontend ELF3를 대조했다. 현재 설치 config를 기존 installed runtime_handler_config로 검증한 뒤 개발 호스트의 새 writer로 독립 옵션2개를 작성했다. 원래 Go generated options.Options와 deterministic bytes 전체가 일치하며 각 기존 CPU/GPU validator가 수용했다(4회). 실제 설정 custody와 오프라인 decoder 검증이지 실제 Task/Create·GPU 효과가 아니다.

host·클러스터 변경/새 key·CNI·token/source CAS/daemon·kubelet 신호/BPF/GPU0이다. image523/host544 payload699 유지·새547 CDI와548 writer 설치0·source9의 최신 실제 current는 직전547 증거이며 이번 source TLS 읽기라고 표시하지 않는다. 제품4 UID/spec/Ready와 Secret hash/API·DB Pod/node boot/helper를 전후 확인했다. 수동 DB/보존35DB/old product API·DB 접촉0·기존 snapshot의 old namespace UID GET-only는 구분한다. 공식 사용자 API/CLI 읽기를 이번에 다시 했다고 표시하지 않는다.

## 시험과 보존

신규36 포함 관련10파일 **600 수집/실행/통과**·실패/오류/skip0·경고2·481.99초다. 최종 source1497·고유 case ID·전체 collection/JUnit를 exact 대조했다. 전체561파일 **15,873 수집만/전수 실행0**이다. 신규 시험은 malformed path/flag/type/크기·config/backend 변경 거절·원본 보존·delete/kill routing 분리·32 경쟁·새 프로세스2 재작성·실제 upstream Go decoder/기존 CPU·GPU validator의 4 flag 조합 exact equality를 포함한다. TEST 정책/로컬 kernel/process/Go 증거는 클러스터 native 실행 권위가 아니다. 초기26 집중 통과는 최종 회귀에 중복 합산하지 않는다. 개발 shell의 PATH에 gofmt가 없었던 첫 formatter 호출은 기존 offline Go 경로로 보정했고 native70/uv.lock/SQL 변경0이다.

기존 source1493/native70/SQL001..062·uv.lock63/원본11·동결45/서명 이력·직전16증거/private1962 보존을 확인했다. 새 /tmp fixture 사용·자체 PostgreSQL 잔존0·보존35DB 미사용이다. Ruff/format·mypy·gofmt·설계/OpenAPI/고정 CRI descriptor/diff와 문서 링크/비밀 scan은 최종 증거의 static_review를 따른다. upstream 기준은 기존 offline containerd API v1.10.0의 oci.proto 및 generated Go message이며 파일 SHA는 증거에 보존한다. 별도의 handwritten native packet이나 동결 proto 변경은 없다.

## 다음 필수 개발·시험

독립 native 옵션 준비 결함은 보정했으나 아직 완전한 first-start 선언은 아니다. P1-O3의 남은 Create fixed opaque·ARM source/infrastructure와 원래 caller incarnation·한 retained original manager/primary/kubelet FD lifetime·조건부 원복을 연결한다. 이미 공급한 CNI/키/archive는 재사용한다. 필요한 새 구현을 포함한 coherent 설치/source current를 실제 효과 전에 확인→공식 actual group/Pod selector와 checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 중앙 비영 정산/다중 노드가 필수다.

같은 설치의 P2 공식 사용자/복구→P3 운영/runbook·RC/최종 전수 회귀를 이어간다. first whole/GPU/반환/정산·첫 배포판은 미완료다. 동일 승인 재질의·선택 기능/완료 조건 축소·Unknown/Credit/slot 강제 해제0이다. 효과 직전 현재 환경·권한·source/scope/UID/boot와 host/CNI/IPAM/log/cache/route 영향을 기존 승인과 대조한다.
