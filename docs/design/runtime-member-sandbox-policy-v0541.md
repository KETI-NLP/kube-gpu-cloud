# 실제 member 값으로 sandbox 정책 연결 — v0.541

기준 `3e8bbce` / v0.540 / DB schema062. [현재 상태](status.md), [수정계획](release-simplification-revision-plan.md), [최종 검증](../evidence/runtime-member-sandbox-policy-v0541-2026-10-11.json)을 함께 본다. P1-O3의 실제 입력 연결이며 새 source/profile/API/journal/권위/회계기를 추가하지 않는다.

## 왜 변경하는가

기존 exact sandbox opaque는 labels/hostname/log directory/cgroup parent와 플랫폼 deadline/revision까지 고정값으로 요구한다. Pod/group/UID/deadline은 공식 실행과 중앙 승인 뒤에야 생기므로, 사용자 시작 전에 이 값을 발명해서 입력을 준비하거나 다른 API Pod의 residue를 복사할 수 없다. 기존 API Pod의 실제 RO 진단과 현재 사용자 compiler를 대조해 member 종속 값과 독립 운영자 runtime 값을 분리했다.

기존 미해석 `gpu-platform-current-member-host-execution/v1` 선언에 다음 **명시적 닫힌 작성 recipe**만 선택적으로 허용한다. 이것은 지원 범위를 늘리는 선택 기능이 아니라 현재 설치의 첫 실행 준비를 가능하게 하는 경로다. 기존 recipe 없는 exact 경로는 그대로다.

```json
"sandbox_member_fields": {
  "pod_log_root": "/var/log/pods",
  "cgroup_driver": "systemd"
}
```

기존 deferred Run/Create·original custody·kubelet annotation 계약을 요구한다. base opaque에 labels/hostname/log directory/cgroup parent 또는 플랫폼 revision/deadline이 이미 있으면 중앙 조회 전에 거절한다. recipe의 unknown key·다른 root/driver·미래 UID·profile도 거절한다. full bound execution은 이 recipe를 받지 않는다.

## 구현과 경계

`runtime_member_resolution.bind_execution`은 실제 중앙 target/preparation과 원래 `OriginalMemberGraph.before_store`를 사용한다. 전후 Pod를 full `pod_view`로 비교하고 같은 현재 중앙 preparation을 재검사한 뒤, `runtime_member_sandbox_policy.compile_opaque`로 member 종속 필드만 작성한다. 중앙 template의 group/role·revision/deadline을 실제 Binding과 대조한다. 임의 API/runtime 주석은 base 운영자 정책과 일치해야 하며 자신을 승인하지 않는다. 기존 CNI API 결과·kubelet-local annotation 분리는 기존 계약 그대로다.

실제 metadata/target에서 labels와 짧은 기본 hostname, namespace/name/UID의 log directory를 연결한다. 기존 사용자 compiler의 per-container CPU/memory requests=limits를 확인해 default-root/systemd Guaranteed Pod cgroup 문자열을 작성한다. 이 문자열은 경로 **비교 입력**일 뿐 실제 cgroup 생성·권한·placement·GPU grant가 아니다. 해당 규칙은 [Kubernetes sandbox 생성 코드](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/kuberuntime/kuberuntime_sandbox.go), [Pod QoS cgroup 코드](https://github.com/kubernetes/kubernetes/blob/v1.35.0/pkg/kubelet/cm/pod_container_manager_linux.go), [systemd 이름 변환 코드](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/cgroup_manager_linux.go)와 실제 양 노드 configz로 대조했다. 다른 driver/root/QoS/FQDN/pod-level resources 지원은 추가하지 않았다.

DNS/security/resource/mount/다른 runtime annotation 등 나머지 operator base bytes는 보존한다. 독립 정책 전체를 Pod나 받은 CRI에서 채택하지 않는다. 작성 결과에는 full Run metadata/handler·CID·미래 요청이 없다. recipe는 제거하고 결과를 기존 full bound `inputs`로 다시 검사한 뒤 반환한다. 최초 저장·effect-time·current/graph/creator lease·original ingress/raw/canonical custody·S1/CAS/native/image/final OCI/device·독립 allocation/fence/물리 반환과 기존 중앙 usage/release·원장·Credit 검사는 유지한다. 실제 받은 Run은 나중에 기존 exact 비교로 심사하며 다른 hostname/log/cgroup/labels/deadline/DNS/privilege를 정상화해 허용하지 않는다.

## 검증 수준과 다음 작업

신규55는 양 rank, 나머지 정책 bytes/원본 보존, malformed/중복 member 선언의 조회 전 거절, bound 경로 recipe 거절, 실제형 중앙/Pod 불일치, 그래프 사이 변경/중앙 철회, received Run 변경 거절, 32 경쟁/IO 금지, 두 새 프로세스 및 공식 prelude의 실제 kernel/private-FD custody·input/token/CA 교체 경쟁이다. 합성 central/Pod/native 양성은 실제 GPU/실행 권위가 아니다. 초기 sandbox 실행의 기존 kernel SELF 거절8/219 통과와 host 집중227/최종 집중235는 보존·최종 관련 회귀에 합산하지 않는다. 최종 관련18파일 **924 수집/실행/통과**·fail/error/skip0·경고2·399.51초·source/고유 case/collection-JUnit exact다. 전체557파일 **15,698 수집만/전수 실행0**이다.

실제 제품4/Secret/API·DB Pod/두 node UID·boot/helper와 공식 TLS 사용자 Draft1/placement1/Ready scope5/policy2/Credit을 전후 보존했다. 같은 기존 read token을 재사용했다. 원래 RO helper로 AMD host536 파일46/payload metadata697·GPU mapping1/CDI3/driver·binary pin, 양 노드 configz와 기존 API sandbox 진단을 읽었다. source4/revision8의 공식 TLS GET·CNI6 pin/SHA·원본 Calico 자격·layout29/빈 구조를 보존했다. default root/systemd/로그 root를 확인했고 **독립 operator base candidate**를 작성·recipe만 파싱했다. 이것은 기존 API sandbox/incoming 채택·완전한 실행 선언·실제 user Run 검증이 아니다. host write/새 자원/source CAS/CNI 실행/새 group·예약/GPU·kubelet 신호/BPF/수동 DB·보존35DB·old pilot 접촉0이다. image523/host536/source8 유지·code539/540/541의 coherent 설치는 아직 없다.

다음은 이번 member recipe/base 후보와 기존 실제 static/공급 원문을 재사용해 남은 Create opaque/native/journal/caller/anchor와 원래 infrastructure PID1/FD lease를 연결한다. 필요한 coherent offline 설치/source current 연결→공식 actual selector·한 retained original manager/primary/kubelet FD·조건부 복구→checked first whole/Owned다. 효과 직전 current 권한/source/scope/UID/boot/primary feature와 host/CNI credential/IPAM/log/cache/route/NP 영향을 기존 승인과 대조한다. 같은 승인 재질의·완료 공급/회전만 반복·준비 전 SELF probe/Unknown0이다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/최종 전수 실행이다. **첫 배포판 미완료**이며 GET/fixture/ACK/Pod 종료로 수용을 추정하거나 Unknown/Credit/slot을 강제 해제하지 않는다. 지원 규모/종료 조건 축소·선택 UI/기능 추가0이다.
