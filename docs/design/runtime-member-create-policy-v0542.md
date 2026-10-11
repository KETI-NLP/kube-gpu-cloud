# 실제 member의 Create 경로 작성 — v0.542

기준 `d365d5a` / v0.541 / schema062. [현재 상태](status.md), [수정계획](release-simplification-revision-plan.md), [검증 기록](../evidence/runtime-member-create-policy-v0542-2026-10-11.json)을 함께 본다.

## 계약과 구현

P1-O3 최초 실행 준비의 남은 Create opaque에는 미래 Pod UID에 종속된 scratch·hosts host path가 있다. 임의 UID를 발명하거나 진단용 API Pod의 경로를 복사하지 않는다. 기존 unbound 선언에만 `create_member_fields: {pods_directory: /var/lib/kubelet/pods}`라는 닫힌 작성 recipe를 받는다. 기존 recipe 없는 exact 경로는 그대로다.

기존 deferred Run/Create·original request custody·`rpc.termination_mount`를 요구한다. 같은 independently pinned pods root를 사용하고 root mismatch/unknown key/미리 채운 host path·중복/누락/readonly scratch·hosts를 중앙 조회 전에 거절한다. base opaque에는 `/tmp`, `/etc/hosts`, `/dev/termination-log` mount가 이미 독립 승인되어 있어야 한다. 새 작성기는 mounts를 추가하거나 flags를 덮어쓰지 않는다.

실제 중앙 preparation과 같은 Pod graph 전후 검사 뒤 중앙 template의 volume/volumeMount와 현재 Pod를 대조한다. `scratch`의 Memory emptyDir를 `/tmp`로 직접 사용하는 기존 사용자 compiler 형식, 비호스트 단일 `engine`, 실제 node/namespace/UID/name을 확인한다. subPath·다른 scratch·hosts override·hostAliases·init/ephemeral/삭제 Pod를 거절한다. 중앙/graph drift와 current 철회는 기존 경로로 거절한다.

`runtime_member_create_policy.compile_opaque`는 `/tmp` host path를 `<원래 pods root>/<실제 UID>/volumes/kubernetes.io~empty-dir/scratch`, `/etc/hosts`를 `<원래 pods root>/<실제 UID>/etc-hosts`로만 작성한다. 경로 문자열은 비교 입력일 뿐 실제 mount/볼륨/소유권/native 승인 증거가 아니다. 다른 storage mount와 security/device/log/annotation/SELinux 등 모든 bytes는 독립 운영자 정책 그대로다. 임의 종료 파일명은 [기존 종료 mount 검증기](runtime-termination-mount-v0525.md)를 재사용한다. 새 file class·normalizer·프로필·journal·권위·회계기0이다.

`bind_execution`은 sandbox/member와 Create/member recipe를 같은 중앙 preparation·Pod graph로 연결하고 둘 다 제거·기존 full inputs/current를 재검사한다. full bound 실행은 recipe를 거절한다. 받은 Create를 작성/정상화해서 승인하지 않는다. 기존 exact opaque 비교, 실제 program/원래 Run/CID, 종료 파일 원래 FD, S1 전체 원문·한 번 시도/무재전송/Unknown, native 최종 OCI/device/image, 중앙 usage/release·원장·Credit 경로는 유지한다.

Kubelet 경로와 종료 파일 생성 규칙은 [공식 v1.35.5 container 코드](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go)와 기존 실제 관측을 구분한다. upstream은 설치된 RKE2 fork ELF에 대한 동일 소스 attestation이 아니다. 실제 사용자 Create의 full received bytes 검증은 아직 없다.

## 시험·실제 수준

신규53 시험은 독립 base 보존/recipe 제거, 중앙 조회 전 실패, Pod/volume/UID/graph 변경, sandbox+Create recipe 통합, 실제 받은 TEST Create의 경로/flags/log/annotation/device/security 변조 거절, 기존 termination random class, 32 순수 경쟁, 두 새 프로세스 및 공식 prelude의 실제 kernel/private input/token/CA custody 경쟁이다. 검토 중 volume list를 기존 projection에 직접 전달하면 quantity 경로 문맥이 사라지는 문제를 보정했다. 기존 정확한 quantity projection을 재사용해 `33554432=32Mi`를 허용하고 `31Mi`는 거절한다. 합성 central/Pod/native 양성은 실제 host/GPU 권위가 아니다. 최종 관련21파일 **1,110 수집/실행/통과**·fail/error/skip0·경고2·430.42초·source/고유 case/collection-JUnit exact다. 전체558파일 **15,751 수집만/전수 실행0**이다.

초기 sandbox 실행의 기존 SELF 거절8/79 통과와 host 집중132 통과·통합 fixture 주석 누락1 실패/132 통과·보정 집중133/수량 집중53 통과를 보존·최종에 합산0이다. 잘못된 파일명의 수집 exit4/실행0과 수량 수정 전 source로 시작한 중간 회귀도 보존·최종 검증에 합산하지 않는다. 제품 guard 완화0·TEST Pod의 누락 주석과 기존 정확한 수량 비교의 호출 문맥을 보정했다.

실제 동일 승인 RO helper·원래 Rancher 자격으로 제품4/Secret/API·DB Pod/두 node UID·boot/helper 전후와 AMD host536 파일46/payload metadata697/device mapping1/CDI3·원래 binary/driver pin·양 노드 configz·기존 API sandbox 진단을 확인했다. kubelet pods root pin은 v541과 대조한다. recipe는 로컬 TEST 계약으로 시험했으며 실제 root actor에서 실행하는 완전한 사용자 선언은 아직 없다. 진단 Pod/native RPC의 사용자 정책 채택0·새 fixture token/권한/범위 연장0이다. host write/새 자원/source CAS/CNI 실행/group·예약/GPU/kubelet 신호/BPF/수동 DB·보존35DB·old pilot 접촉0이다. source8/사용자/Credit의 이번 새 공식 API 검사로 이전 기록을 소급 표시하지 않는다.

## 미완료와 다음 개발·시험

image523/host536/source8 유지·code539..542 coherent 설치·완전한 독립 startup 선언/실제 first whole/Owned/GPU/적격 물리 반환/기존 비영 중앙 정산은 미완료다. 다음은 두 member recipe와 공급 원문/static pin을 재사용해 독립 Create 나머지 fixed policy/native/journal/caller/anchor·원래 infrastructure PID1/FD lease를 준비한다. 필요한 coherent offline/source current 연결→공식 actual group/Pod selector·한 retained original manager/primary/kubelet FD·조건부 원복→checked first whole/Owned다. 효과 직전 현재 권한/source/scope/UID/boot/primary feature·host/CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인을 대조한다. 동일 승인 재질의·완료 공급/회전 반복·준비 전 SELF probe/Unknown0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/전수 실행이다. 첫 배포판 미완료·GET/fixture/ACK/Pod 종료의 물리 반환/권위 해석0·Unknown/Credit/slot 강제 해제/새 프로젝트 우회/선택 기능/종료 조건 축소0이다.
