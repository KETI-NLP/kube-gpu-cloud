# 최신 kubelet 작성기와 양 노드 coherent 공급 — v0.567

기준 `e8d6c1c` / source566 / schema062. [직전 작성기](runtime-independent-kubelet-fields-v0566.md)의 local/pure 준비와 [이번 실제 검증](../evidence/runtime-coherent-kubelet-host-acceptance-v0567-2026-10-12.json)을 구분한다. P1-O3 실행에 필요한 최신 코드 공급이며 실제 GPU·반환·비영 정산·첫 배포판 수용은 아니다.

## 계약과 실제 영향

기존 공식 offline v6 설치물과 material v2의 loader/current/CAS/멱등 재전송을 재사용한다. 최신 source payload706과 **새로 빌드한** AMD64/ARM64 daemon·shim·whole frontend ELF6을 같은 inventory로 묶는다. 이전 ELF를 새 inventory로 다시 표시하지 않는다. 고정 upstream1409는 빌드 전후 보존한다. wheel7·dependency31/arch·lock export를 포함하며 credentials/key는 capsule에 넣지 않는다.

기존 설치는 덮어쓰지 않고 새 불변 prefix `/var/lib/gpu-platform/runtime-pilot-9498dfbeddcfeee9ac3d7ae3fb0b76fe`에 공급한다. 원래 parent·link pin·native key·archive/pause·CNI config/ELF와 copied file의 inode/owner/mode/SHA를 대조한다. CNI 자격의 현재 SHA는 원래 CA·protected Kubernetes Service·Canal SA와 실제 TLS SelfSubjectReview로 인증한 뒤 한 번 고정한다. 원문 출력/복사·자체 자격 회전·과거 SHA 변경·CNI ADD/DEL은 하지 않는다.

같은 source ID/principal/node scope/device/capabilities를 유지해 새 설치 manifest와 material을 기존 CAS로 연결한다. AMD source11→12·ARM2→3 각4이며 exact replay는 같은 material을 반환해야 한다. FIRST/current는 새 epoch의 source 초기화이지 실제 allocation/fence/반환이 아니다. 빈 retained/ACK를 실행 권위로 해석하지 않는다. 옛 token401과 stale CAS412를 확인하고 원래 임시 Pod/NetworkPolicy를 UID/RV 조건으로 정리한 뒤 **독립 helper**가 current와 파일 보존을 재검사한다. 불확실한 효과를 timeout/재시도로 덮어쓰지 않는다.

현재 환경·권한·scope와 승인된 installer3cap·hostPID·AppArmor Unconfined·RO host root·RW exact `/var/lib/gpu-platform`를 효과 전에 대조한다. system namespace의 임시 CPU Pod4/NetworkPolicy4만 생성한다. native13/SELF·새 RBAC·원래 kubelet route/signal·BPF·GPU 요청·사용자 group/reserve를 이번 공급 작업으로 시작하지 않는다. 제품 image523·기존 제품/Secret/DB PVC는 변경하지 않는다. 보존35DB 시작/migrate·수동 SQL·Unknown/Credit/호출 slot 강제 해제는 없다.

## 시험과 증거 구분

관련7파일 237 수집/실행/통과, 신규0·JUnit75.431초·경고2·fail/error/skip0이다. source1526과 collection/JUnit case가 정확히 같다. 전체575파일 16,472는 **수집만**, 전수 실행0이다. 직전670 통과는 이전 결과이며 이번 통과 수에 합산하지 않는다. 로컬 capsule staging·AMD fresh offline CLI27과 양 노드 실제 설치 CLI27/arch를 각각 구분한다. ARM 로컬 ELF 검사는 ARM 실제 실행 수용이 아니다.

과거 scope를 계속 조회한 private 사전 스크립트는 current Ready3 namespace/Queue를 조회하도록 보정했다. 두 helper의 host-root mount는 독립 GET에서 여전히 readOnly였으며 원래 guard를 낮추지 않았다. 필수 모드 인자 누락/지원하지 않는 모드는 I/O 전에 거절됐다. ARM source 사전 확인은 다른 노드의 설치 Pod가 남아 있을 때 변경 전에 거절됐고, 해당 Pod의 알려진 UID 정리 뒤 다시 검증했다. 실패 기록을 보존하고 native/DB/GPU 실패나 성공으로 합산하지 않는다.

양 노드 최종 설치/현재 source·TLS/current/정리·회귀·보존·문서 검토의 구체적인 hash와 결과는 연결된 검증 JSON에 봉인한다. SQL001..062/uv.lock·원본11/동결45·native70·서명 이력·직전35증거/private4953를 보존한다. 현재 user API/CLI TLS와 `gp_api` native DB TLS READ ONLY로 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0과 제품4/Secret/API·DB Pod/node/helper를 전후 대조한다.

## 다음 필수 개발·실제 시험

완료한 작성기/공급/source 초기화는 같은 이유로 반복하지 않는다. 설치566/source12·3, 같은 Ready scope `d6554cc2-8358-4da8-824d-382bb528c0e7`/placement2를 재사용한다. scope 만료는 `2026-10-12T14:21:25.133645Z`이며 연장/과거 Unknown 우회는 하지 않는다.

P1-O3의 다음 증분은 한정 live Kubernetes/operator 자격의 private-FD custody와 fresh original SELF/caller·manager/primary/kubelet를 실제 전체 수명에 유지하는 것이다. 실행 SA의 제한된 GET과 bootstrap control 자격을 혼동하지 않는다. 원래 `Runtime.bind_execution`과 공식 실제 group/Pod 연결을 재사용하고 종료한 holder/FD metadata를 새로운 owner로 채택하지 않는다. 사전 준비를 끝내기 전에 group/reserve를 만들어 제한 시간을 소모하지 않는다.

그 다음 full actual CRI/OCI·first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 usage/release·원장·Credit의 비영 정산/다중 노드 → 같은 설치 P2 사용자/복구 → P3 운영/runbook·RC/최종 전수다. 이미 승인된 같은 범위는 재질의하지 않으며 실제 효과 직전 현재 신원·권한·영향을 대조한다. 선택 UI나 새 권위/회계기로 종료 조건을 늘리지 않는다. **첫 팀 사용 배포판은 미완료**다.
