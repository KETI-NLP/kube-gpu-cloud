# v0.563 — 실제 device-plugin CDI 식별자와 실행 계정 TLS 경계

기준 `3c86f28` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-device-plugin-cdi-access-v0563-2026-10-12.json), [이전 독립 자원 준비](runtime-independent-guaranteed-resources-v0562.md)를 잇는다. P1-O3 필수 호환성 수정이며 GPU 실행·물리 반환·첫 배포판 완료 기록이 아니다.

## 기존 계약을 유지한 구현

기존 `runtime_cdi_annotations.declaration/residue`에 선택적 `qualified_prefix`를 추가했다. 원래 한 키 계약과 `nvidia.com/gpu=` 기본값은 동일하다. 운영자가 받은 CRI와 독립적으로 명시한 경우에만 정확한 `k8s.device-plugin.nvidia.com/gpu=`를 허용한다. 임의 vendor/class, `all`, index, MIG, 추가 장치, 묵시적 vendor 전환은 거절한다. 새 profile/source/journal·회계기는 없다.

승인된 원문 `CDI_devices`의 전체 집합은 독립 allocation plan의 full-GPU UUID와 같아야 한다. 순서는 승인 원문 그대로이며 incoming 배열·annotation 값도 정확히 같다. 정규 UUIDv4인 기본 NVIDIA annotation key 하나만 비교 사본에서 제거한다. 다른 resource/annotation/unknown-field bytes는 원래 전체 opaque 심사에 남는다. 원래 수신 bytes·S1·현재 member/native/중앙 권한·CAS/멱등성·usage/release/원장/Credit는 그대로다. CDI spec 조회·hook/device/env 주입이나 allocation/fence 권위가 아니다.

고정 NVIDIA v0.19.2 소스에서 두 CDI 전략은 annotation과 CRI CDI 목록을 작성하고, 추가 class가 유효하면 별도 요청을 더할 수 있다. 이 upstream 설명은 실제 Allocate 응답이나 GPU 수용 증거가 아니다. [Allocate 생성부](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/plugin/server.go), [CDI class 생성·AdditionalDevices](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/cdi/cdi.go).

## 이번 실제 검증

효과 전 기존 Rancher subject·node UID/boot/helper·제품 UID를 대조했다. 현재 두 plugin Pod/DS와 ConfigMap을 GET하여 image `v0.19.2`, `cdi-annotations,cdi-cri`, UUID 전략을 확인했다. 제한된 기존 로그는 과거 시작 시점의 자료이며 현재 효과 설정이나 Allocation 응답으로 표시하지 않는다. 현재 owner-root 읽기의 CDI 원문과 독립 GPU mapping을 별도로 대조했다.

AMD에는 device-plugin GPU JSON class 하나, ARM에는 그 GPU class와 **`k8s.device-plugin.nvidia.com/mofed=all`** 비어 있지 않은 class가 있다. 최종 pure 모듈6개는 SHA 확인 후 기존 helper의 stdin 메모리에만 공급했다. AMD 후보의 CDI 정책·names 두 항목만 독립 수정한 정적 준비가 통과했다. ARM은 `AdditionalCDIClassRejected`로 후보 작성/host 효과 전에 거절됐다. 양 노드 호환 완료로 보고하지 않으며 plugin DS·RDMA/device/OCI 권한을 변경하지 않았다. 이전 actor/SELF lifetime은 종료 상태다.

현재 namespace `gpu-platform-p-e120bd32-d6554cc28358`의 원래 `agent-execution` SA UID를 대조하고 짧은 TokenRequest를 사용했다. 자격 원문은 개발 증거 파일/host/Secret에 저장하지 않고 protected stdin으로 원래 API Pod의 private `/dev/shm`에만 전달했다. 실제 native Kubernetes TLS에서 SSR1·SSAR13을 확인했다. kube-system/자기 namespace/지정 node2 GET은 200·UID 일치, 지정 RuntimeClass GET은 403이었다. 자기 namespace StatefulSet GET도 SSAR 거절이다. Secret GET·자기/격리 system namespace Pod 생성·다른 node GET·namespace list 거절을 유지한다. 실행 계정 자격과 별도 host bootstrap 권한을 혼동하거나 broad owner token으로 대체하지 않는다.

진단 초기에는 잘못된 컨테이너명, 원래 route-refresher sidecar를 제외한 단일 컨테이너 가정, 출력 경로/import 누락을 거절했다. 세 번째 발급의 TLS 읽기는 성공했으나 GET loop의 `path` shadow 때문에 임시 파일 정리가 실패했다. 해당 원래 파일 **1개만 token SHA·현재 owner·0600·regular 조건을 대조해 삭제하고 부재를 확인**했다. 복구 불가한 임시 토큰 파일이며 원래 제품 Secret은 보존했다. 이후 별도 label에서 수정된 검사·정상 finally 정리·환경 보존까지 성공했다. 발급4회/각600초 요청과 실패 이력은 보존하며 과거 로그를 수정하지 않았다. 현재성이 입증되지 않은 자격을 배포 경로에 채택하지 않는다.

공식 user API/CLI TLS와 gp_api native DB TLS READ ONLY에서 Ready scope3/placement2/Draft1/policy2/Credit 및 중앙 group/예약/hold/authority/usage/ledger0을 확인했다. 제품4/Secret/API·DB Pod/node/helper는 전후 같았다. 이번 cluster resource 생성·수정·삭제, host 쓰기·권한 변경, source CAS/FIRST/key/CNI 공급, kubelet route/signal/BPF/GPU/예약, DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0이다. 인증 리뷰/TokenRequest POST를 실제 실행으로 해석하지 않는다.

## 시험과 보존

최종 관련10파일 **558 수집/실행/통과**, 신규37, fail/error/skip0·경고2·188.00초다. collection/JUnit case와 source1521을 정확히 대조했다. 초기95·정렬 전558 통과는 합산하지 않는다. 전체571파일 **16,293 수집만/전수 실행0**이다. 새 /tmp PostgreSQL fixture는 종료됐다. 다른 source1519/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전31증거/private4478을 보존했다. 최종 lint/type/design/OpenAPI/CRI/diff·링크/비밀 검토 결과는 검증 JSON에 기록한다.

## 다음 필수 개발·시험

P1-O3의 다음 입력 묶음은 **기존 공식 scope/catalog 경로의 지정 RuntimeClass·namespace StatefulSet GET-only 연결**과 **ARM 추가 CDI 요청의 opaque 비교를 OCI/RDMA/device 권위와 분리하는 최소 호환성**이다. 기존 immutable plan은 수동 덮어쓰지 않고 current UID/승인/CAS·감사를 유지한다. 추가 class를 자동 수용하거나 GPU-only fixture로 ARM 실제 상태를 대체하지 않는다. 이는 새 RDMA 기능 지원 작업이 아니다.

독립 security/DNS/mount/full CRI·OCI 및 한정 live credential custody를 완결한 뒤 한 번의 coherent 공급/current로 연결한다. fresh original caller/SELF·manager/primary/kubelet 전 수명 유지 → 예약 전 검사 → 공식 actual group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/runbook·RC/최종 전수다. 이미 승인된 같은 범위는 재질의하지 않으며 과거 source 공급·정적 준비만 반복하지 않는다. 첫 팀 사용 배포판은 미완료다.
