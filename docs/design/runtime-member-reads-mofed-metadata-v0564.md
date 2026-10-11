# v0.564 — 실제 member GET 연결·MOFED 요청 metadata의 권위 분리

기준 `50970d6` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-member-reads-mofed-metadata-v0564-2026-10-12.json), [직전 CDI·TLS 경계](runtime-device-plugin-cdi-access-v0563.md)를 잇는다. P1-O3의 두 실제 호환성 결손을 수정한 증분이며 실제 GPU 실행·물리 반환·첫 배포판 수용 완료가 아니다. 동일 승인 범위는 재질의하지 않았다.

## 구현 계약

기존 `render_release_pilot_route_rbac.py --member-graph-only`의 canonical v3 출력은 원래 실행 namespace의 `agent-execution`에 **자기 namespace StatefulSet GET**과 **이름이 `gpu-platform-scoped`인 RuntimeClass GET**만 더한다. Role/Binding·ClusterRole/Binding 총4개이고 list/watch/write, 다른 namespace/RuntimeClass, Secret·Pod 생성 권한은 없다. StatefulSet은 미래 실제 member 이름을 미리 알 수 없어 namespace 전체의 named GET이며 list 권한은 아니다. namespace=product namespace/UID, 원래 SA 이름·UID, 단일 RuntimeClass/UID를 명시하고 route/node/DNS/controller/webhook/resource-budget 권한과 혼합하지 않는다. 기존 v1/v2 CLI는 필수 인자를 여전히 검사한다.

기존 `serving_catalog_scope_access.py`의 같은 v1 install/journal/current/receipt 경로를 재사용한다. 새 회계기·source·profile·권위 journal은 없다. Ready scope·현재 승인·만료·기존 owned11·cluster SSR·namespace/SA/RuntimeClass UID를 효과 전에 재검사한다. 원래 scope 실행 SA pin과 render pin의 일치를 추가 검사하고 새 member plan에는 API/worker consumer를 거짓 연결하지 않는다. 재시작/응답 손실 시 원래 intent·UID로만 관찰하며 원래 객체 부재를 재생성 성공으로 채택하지 않는다. 원래 객체의 UID/RV 조건부 철회·이력·동시 잠금은 유지한다. nonce annotation만 손실한 **이미 pin한 원래 UID의 정리**를 새로운 승인 요구로 막지 않는다. SA/namespace/RuntimeClass UID가 바뀌면 새 이름을 생성하므로 기존 이름으로 재설치를 채택하지 않는다. Kubernetes Binding 자체는 SA **이름**을 참조하며 UID-bound credential이라고 주장하지 않는다.

기존 `runtime_cdi_annotations.declaration/residue`의 선택적 `mofed_metadata_only`는 정확한 bool `True`와 device-plugin qualifier에서만 유효하다. 독립 allocation의 full GPU UUID 전체와 추가 이름 **하나** `k8s.device-plugin.nvidia.com/mofed=all`만 비교한다. 누락/중복/순서/annotation 값 변조, coercion, 다른 class·index·임의 `all`은 거절한다. legacy 기본값·전체 opaque/S1은 동일하며 다른 incoming bytes를 고쳐 쓰지 않는다. 추가 이름은 metadata일 뿐 CDI spec lookup/hook/device/mount/env/OCI/RDMA 주입·권위가 아니다. GPU compiler 출력은 GPU-only 독립 기준과 같다. 원래 compiler의 options/mapping 정규화를 거치므로 raw template와 같다고 주장하지 않는다.

Create의 환경 변수는 opaque 비교 밖의 기존 중앙 `validate_requests`가 full Create/S1에서 검사한다. 이 증분에서 환경 변수 guard를 완화하거나 들어온 변수를 중앙 program에 자동 채택하지 않았다. 전체 중앙 usage/release·원장·Credit, 현재 권한·CAS·멱등성·불변 이력·원자 회계·감사는 그대로다.

고정 NVIDIA v0.19.2는 GPU CDI 이름 뒤 추가 class를 붙일 수 있다. 또한 모든 장치 전략이 CDI여도 활성 flag에 따라 `NVIDIA_GDRCOPY/GDS/MOFED` 제어 환경 변수를 Allocate 응답에 넣는다. 이는 **upstream 코드에서 예상한 다음 독립 입력**이며 현재 실제 Allocate 응답이나 활성 flag를 입증한 기록이 아니다. 현재 CDI 원문만으로 전체 CRI 호환을 선언하지 않는다. [Allocate·CDI 응답 생성부](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/plugin/server.go), [AdditionalDevices 생성부](https://github.com/NVIDIA/k8s-device-plugin/blob/v0.19.2/internal/cdi/cdi.go).

## 실제 pilot 수행과 효과

효과 전 원래 Rancher subject, 같은 scope3/placement2·만료·SA/namespace/RuntimeClass/cluster/node UID·boot/helper·제품 신원을 대조했다. 독립 대상이나 권한을 확장하지 않고 위 GET-only4개를 공식 prepare/execute로 최초 생성했다. 재실행은 POST0·현재 재검사 통과이며 actual UPDATE/DELETE0이다. `verify`의 보존 receipt만으로 현재 권한을 주장하지 않고 별도 reopen의 current를 확인했다. plan SHA `f942958e6b5e0f057a7fd739e22305f2a5ea54984469de0a58118791aa4afe75`, receipt SHA `8c06a5ecde55acfcb317be5f507c2935335d32bd767632df2cf74c442865cc3b`다. 실제4 UID와 private 불변 입력은 검증 JSON에 봉인했다.

원래 실행 SA UID `d5d613ae-c886-4e15-a76a-5963fbfb2343`의 600초 요청 TokenRequest1회로 native TLS SSR1·SSAR22를 실행했다. 허용8·거절14이며 추가 GET2만 허용됐다. 실제 kube-system/자기 namespace/node2/RuntimeClass GET5는 모두 200·현재 UID 일치다. 자기 StatefulSet GET은 SSAR 수용이고 실제 아직 없는 member의 GET 성공으로 표시하지 않는다. 다른 RuntimeClass/namespace, list/watch/write, Secret·Pod 생성 거절을 유지한다. 자격은 protected stdin·원래 API private shm에만 전달했고 finally 삭제를 확인했다. host/개발 파일/Secret에 원문 token을 저장하지 않았다. host-path live 자격 custody는 아직 수용하지 않았다.

AMD/ARM의 현재 CDI·GPU·driver·infrastructure를 owner-root 독립 읽고 SHA 검증한 pure 모듈6개를 기존 helper의 stdin 메모리에만 전달했다. 이전 후보의 CDI 정책·names만 바꾼 양 노드 **pure 정적 준비**가 통과했다. AMD template SHA `434607fca812cafcc00af0498c072c9fbd1a208a4aba0c340adc8d8b2f0d6a23`, ARM `3e9fa67f8289b092c73b0a13d085fddf7a6b2adec1884904030d86f885aa7507`이다. ARM metadata opt-in은 nonempty CDI 원문과 맞췄으나 spec를 OCI에 주입하지 않았다. 원래 actor/SELF lifetime은 종료 상태이며 copied candidate는 실제 native 권위가 아니다.

제품 image523/host557(payload705·AMD source11/ARM2)는 그대로다. 제품4/Secret/API·DB Pod/node UID·boot/helper 및 공식 user TLS의 Ready scope3/placement2/Draft1/policy2/Credit를 보존했다. gp_api native TLS READ ONLY 두 읽기와 직전563 중앙 group/예약/hold/authority/usage/ledger0이 같았다. private `central-before`는 최종 after-grant 읽기의 label이므로 이름을 시간순 증거로 오해하지 않는다. own loopback DB relay는 원래 pidfd terminal·port 폐쇄를 확인했다. 새 host 쓰기/설치/source CAS/FIRST/key/CNI 공급/kubelet signal/BPF/GPU/예약·DB 쓰기·보존35DB/Unknown/Credit/slot 강제 해제0이다. 새 source TLS current 수용0이며 마지막 current는 이전 증거다. GET/404/ACK/Pod 종료/정적 준비는 allocation/fence/물리 반환·정산 권위가 아니다.

## 실패·경쟁·재시작 시험과 보존

신규55개는 GET 최소권한/렌더 거절/current 승인·만료·SA·RuntimeClass 변화/응답 손실·재시작·정확 재전송/현재 객체 부재/foreign UID·aggregation·subject·verbs/known UID 철회/동시 잠금과 CDI bool coercion·추가 class·변조·순서·full central/compiler 독립 기준·병렬·새 프로세스를 검증한다. Fake cluster와 새 /tmp DB 증거는 실제 권위와 구분한다.

최종 관련12파일 **448 수집/실행/통과**(434+14·고유 case·신규55·JUnit 합산306.82초·경고4·fail/error/skip0), source1523·collection/JUnit exact다. 전체573파일 **16,348 수집만/전수 실행0**이다. 새 /tmp PostgreSQL fixture는 종료됐다. 초기2fail/44pass와3fail/51pass·보정 후92pass는 최종에 합산하지 않는다. fixture runtime method/응답 손실 속성, opaque 밖 중앙 env 시험 기대값, 정규화 후 GPU 비교, 원래 UID 정리 기대값을 수정했고 제품 guard는 완화하지 않았다. 초기 script mypy 중복 module 오류는 `--explicit-package-bases`로 올바르게 검사했다.

private DSN의 잘못된 role label과 손으로 옮긴 RuntimeClass UID 한 자리 오류는 효과 전에 거절됐다. 원래 `gp_serving_scope_worker`의 TLS/자격과 현재 공식 placement UID를 직접 대조한 별도 불변 입력으로 재시도했다. 실패 파일과 이전 원본은 보존한다. 다른source1517/native70, SQL001..062·uv.lock63, 원본11/frozen45·서명 이력, 직전32증거/private4584를 SHA·bytes로 확인했다. 최종 정적/링크/비밀 검토는 검증 JSON에 기록한다.

## 다음 필수 개발·실제 시험

P1-O3에서 device-plugin 제어 환경을 **중앙 program과 독립적으로 고정**하고 남은 security/DNS/mount·전체 실제 CRI/OCI, original 한정 live Kubernetes credential custody를 연결한다. cluster-wide plugin 기능을 임의로 끄거나 incoming bytes로 독립 policy를 생성하지 않는다. 완료 GET 설치·source 공급을 반복하지 않는다.

fresh original SELF/caller·manager/primary/kubelet 전 수명과 효과 직전 권한/UID/boot/source/current를 유지하는 한 coherent 공급/검사 → 공식 실제 group/Pod → first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 비영 중앙 정산/다중 노드 → 같은 설치 P2 API/CLI/worker 사용자·복구 → P3 운영/runbook·RC/최종 전수다. 첫 팀 사용 배포판은 미완료이며 선택 UI/새 회계기/승인 재질의로 종료를 미루지 않는다.
