# v0.565 — 독립 device-plugin 제어 환경과 원래 중앙 program 연결

기준 `55c3239` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-device-plugin-controls-program-v0565-2026-10-12.json), [직전 member GET·CDI 경계](runtime-member-reads-mofed-metadata-v0564.md)를 잇는다. P1-O3 필수 CRI/OCI 호환성 증분이다. 실제 GPU·allocation/fence·물리 반환·정산·첫 팀 사용 배포판 수용은 미완료다.

## 구현 계약과 권위 경계

새 pure `runtime_device_plugin_environment.independent_environment`는 정확한 세 bool flag `gdrcopy_enabled/gds_enabled/mofed_enabled`를 모두 명시해야 한다. True만 해당 `NVIDIA_GDRCOPY/GDS/MOFED=enabled` literal을 만들며 False는 부재다. 누락·추가 flag·문자열/정수 coercion은 거절한다. `controls`는 기존 manager 환경에서 이 세 변수만 비교용 사본으로 읽고 값은 정확한 문자열 `enabled`만 허용한다. producer/received CRI/Pod/CDI spec를 조회하거나 정책으로 채택하지 않는다.

기존 `runtime_gpu_host_execution._independent_inputs`는 부적합한 제어 값을 writable startup 전에 거절한다. 같은 원래 `gpu.runtime_environment` 입력을 `runtime_program.ServingProgram`이 검증한다. 기록 형식/profile·중앙 응답·사용자 draft/환경·binding·options와 program intent hash는 바뀌지 않는다. **중앙은 여전히 원래 사용자 draft/intent를 승인하고, runtime 제어 값은 기존 trusted manager 입력으로 별도 runtime/program/OCI identity에 고정된다.** 중앙이 새 flag를 승인한 응답이라고 주장하지 않는다.

기존 `runtime_member_requests.validate_requests`는 현재 graph로 검증한 Pod의 사용자·Secret·LWS 환경을 유지하고 독립 manager의 제어 변수만 exact 비교에 더한다. 중앙 Pod 환경과의 충돌·중복을 거절하며, CRI의 누락/추가/값 변경을 수정하거나 자동 수용하지 않는다. 원래 `resolved_environment`와 OCI renderer는 같은 ServingProgram을 사용하므로 최종 OCI에도 동일 literal만 들어간다. OCI의 추가/변경/중복 환경·draft/options 변화는 기존 최종 검사에서 거절한다. producer identity 고정 후 manager 입력을 바꾸면 기존 current guard가 거절한다.

legacy 제어 값이 없는 경로와 전체 wire/S1·중앙 usage/release·원장·Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계·감사를 유지한다. 새 top-level 실행 계약/profile/source/권위 journal/회계기0이다. 제어 값만으로 CDI lookup·GPU/RDMA/device/mount/hook 권위를 주지 않는다. `NVIDIA_VISIBLE_DEVICES=all` 같은 추가 제어는 여전히 거절하며 cluster-wide plugin 설정을 끄거나 바꾸지 않았다.

고정 NVIDIA v0.19.2는 세 flag의 기본값을 True로 정의하며 모든 장치 전략이 CDI여도 활성 flag의 제어 환경을 Allocate 응답에 넣는다. 이 코드 설명과 아래 현재 producer 입력은 실제 Allocate 응답이나 GPU 할당 증거가 아니다. [flag 정의·config 기동](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/cmd/nvidia-device-plugin/main.go), [Allocate 응답 생성](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/plugin/server.go).

## 실제 pilot 검증

동일 승인 대상의 원래 Rancher subject·제품·node UID/boot/helper를 효과 전에 대조했다. 기존 plugin Pod의 UID·container ID·Ready/restart/state/명세를 앞뒤 확인하고 원래 PID1의 실행 파일 SHA·단일 executable argv·**allowlist4개만** `/proc/1/environ`에서 읽었다. 같은 `/proc/1/exe --help`의 기본값과 실행 파일 SHA를 다시 대조했다. AMD/ARM 모두 외부 CONFIG_FILE와 세 flag override가 없고 동일 실행 파일의 기본값은 True였다. 이 독립 입력으로 세 `enabled` literal을 명시했다. secret 환경 전체 출력·Allocate RPC·signal·Pod/DaemonSet/host/GPU 변경0이다. 이는 짧은 producer snapshot이지 future admission이나 retained original native lifetime이 아니다.

현재 CDI·GPU/driver·infrastructure 입력을 독립 읽고 SHA 확인한 pure 모듈7개를 기존 owner-root helper의 stdin 메모리에만 전달했다. 직전564 후보에서 **`gpu.runtime_environment`의 세 제어 literal만 추가**한 양 노드 정적 준비가 통과했다. AMD template SHA `3054f5fa7bcffe973ce9414e341fa34760053f5b09d7f3c48cd7cd0bc0e0eaf6`, ARM `e195d644e904ad92ca6ed855b09502e0b7990cd1b2fe49d08f88b566d5a5b68a`다. 이전 actor/SELF는 종료 상태이고 정적 준비에서 실제 central program/graph/native 권위를 발행하지 않았다.

제품 image523/host557(payload705·AMD source11/ARM2)는 그대로다. 이번 코드는 개발 소스·pure stdin 검증이며 영구 host/제품 교체0이다. 같은 설치의 공식 user API/CLI TLS·gp_api native TLS READ ONLY에서 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 제품4/Secret/API·DB Pod/node/helper는 전후 같았다. 원래 short-lived private token2는 같은 issuer/key/subject이며 제품 자격 회전0이다. DB 쓰기·보존35DB·Unknown/Credit/slot 강제 해제0·source CAS/FIRST/key/CNI/설치 공급 반복0·이번 fresh source TLS current 수용0이다. 관측 부재/404/ACK/Pod 종료/환경·metadata만으로 물리 권위를 추정하지 않는다.

## 실패·경쟁·재시작 시험

신규61개는 세 flag의 모든 조합·closed shape/coercion, 양 rank/architecture의 기존 compiler/current graph/full CRI 비교, unapproved/missing/disabled/duplicate/extra 제어 거절, 원래 중앙 draft/options·final OCI exactness, 병렬/새 프로세스 재전송, 예약 전 no-IO 거절, 실제 로컬 kernel peer/원래 OCI renderer 연결을 검증한다. graph/central/native allocation은 TEST port이며 실제 클러스터/GPU 수용과 구분한다.

초기 OCI TEST에서 이미 pin한 producer 뒤 환경을 바꿨을 때 기존 immutable identity가 거절해 1fail/93pass였다. 제품 current guard를 낮추지 않고 fixture의 독립 입력을 원래 producer 고정 **전**으로 옮겼다. 보정 후94pass는 최종 회귀에 합산하지 않는다.

최종 관련15파일 **625 수집/실행/통과**(507+118·고유 case·신규61·JUnit 합산511.08초·경고4·fail/error/skip0), source1525·collection/JUnit exact다. 전체574파일 **16,409 수집만/전수 실행0**이다. 새 /tmp PostgreSQL fixture는 종료됐다. 다른source1518/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전33증거/private4720을 SHA·bytes로 확인했다. 최종 lint/type/design/OpenAPI/CRI/diff·링크/비밀 검토 결과는 검증 JSON에 봉인한다.

## 다음 필수 개발·실제 시험

P1-O3의 남은 독립 security/DNS/mount·전체 실제 CRI/OCI·한정 live Kubernetes 자격 custody를 연결한다. 세 control은 이미 해결했으므로 별도 사용자 draft/placement를 반복 생성하거나 plugin DS를 바꾸지 않는다. 같은 Ready scope3·placement2·기존 GET4를 재사용한다.

fresh original SELF/caller·manager/primary/kubelet 전 수명을 유지하고 효과 직전 권한/UID/boot/source/current를 재검사하는 **한 coherent 공급** → 공식 실제 group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 중앙 정산/다중 노드 → 같은 설치 P2 API/CLI/worker 사용자·복구 → P3 운영/runbook·RC/최종 전수다. 같은 승인 재질의·선택 기능 확대0이며 첫 팀 사용 배포판은 미완료다.
