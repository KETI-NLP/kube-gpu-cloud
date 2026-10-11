# v0.566 — 독립 kubelet 보안·DNS·mount 입력 연결

기준 `0146227` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-independent-kubelet-fields-v0566-2026-10-12.json), [직전 plugin 제어 계약](runtime-device-plugin-controls-program-v0565.md)을 잇는 P1-O3 필수 호환성 보정이다. 실제 GPU·allocation/fence·적격 반환·비영 정산·첫 배포판 수용은 아니다.

## 계약·구현

기존 `runtime_cri_policy.user_kubelet_fields`는 독립 입력 `version/run_as_user/run_as_group/namespace/thermal_throttle_cpus/cluster_dns/cluster_domain/host_searches/selinux_enabled`를 모두 요구한다. 고정 `v1.35.5+rke2r2`의 기존 single-engine·private namespace·RuntimeDefault seccomp·fsGroup==GID·추가 PV/Secret 없는 scratch 계약만 작성한다. 받은 CRI/Pod를 정책으로 채택하거나 호스트에서 값을 자동 발견하지 않는다. UID/GID는 명시적 operator 입력이며 이후 실제 중앙 binding과 재대조해야 한다.

보안 입력은 sandbox/container에 `[GID]` 보조 그룹을 넣고, 기존 drop ALL·noNewPrivs·readOnlyRootfs·seccomp·PID namespace를 유지한다. 중앙 compiler는 AppArmor 선언을 하지 않으므로 kubelet과 같은 **필드 부재**를 작성한다. 이는 Unconfined 선택이나 원래 managed OCI 보안 검사의 완화가 아니다. 기본 masked 경로12 뒤에는 독립적으로 확인한 CPU thermal 경로만 순서대로 추가한다. 없는 CPU 경로나 받은 요청의 추가 경로를 채택하지 않는다.

ClusterFirst DNS는 독립 clusterDNS·domain·실행 namespace와 host search를 결합하고 첫 출현 순서대로 중복만 제거한다. 옵션은 `ndots:5`다. 범위 밖 IP/이름·정수/문자열 coercion·검색 제한 초과는 거절하며 kubelet의 잘림을 임의 수용하지 않는다. 세 known mount의 host path는 빈 값으로 남겨 기존 실제 Pod-root recipe와 원래 termination-file class가 나중에만 처리한다. SELinux relabel 값은 필수 독립 bool이며 모두 같은 유효 상태에 고정된다. 실제 relabel·mount·파일 생성·GPU 권위는 없다.

기존 `prepare_kubelet_template` / 공식 `--prepare --kubelet-inputs <private-facts>`는 보안 dictionary2·DNS dictionary1·mount list1가 **명시적으로 비어 있을 때만** 채운 뒤 원래 `prepare_template`를 수행한다. namespace는 원래 Kubernetes 선언과 같아야 한다. 기존 resource/CDI/control/metadata 정책·네 빈 slot·여섯 template 키는 그대로다. 이미 작성된 정책 덮어쓰기, 미래 selector/name, 실제 member 완료 단계에서 해당 CLI 옵션 사용, `--kubelet-resources` 동시 사용은 거절한다. 원래 private FD custody·current 재검사·원자 배타 발행·재시작 시 덮어쓰기 거절을 재사용한다.

새 profile/source/권위 journal/회계기0, 기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등성·불변 이력·원자 회계·감사 유지다. full opaque/S1·중앙/graph·native/OCI 검사는 변경하지 않았다.

## 고정 공식 생성 규칙

fsGroup·seccomp·AppArmor·masked path는 최종 kubelet security 생성 규칙과 대조했다. AppArmor는 container/annotation/Pod 선언이 없으면 nil이고, fsGroup은 supplemental group에 추가된다. [container security 생성](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/security_context.go), [AppArmor profile 선택](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/security/apparmor/helpers.go), [기본 masked 경로](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/securitycontext/util.go), [possible CPU 순서](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/securitycontext/util_linux.go).

scratch emptyDir의 volume 속성은 relabel을 요청하지만, **최종 CRI**의 `makeMounts`가 이를 실제 `selinux.GetEnabled()`와 결합한다. hosts/termination도 최종 유효 SELinux 상태를 따른다. volume 속성만 보고 True를 고정하지 않는다. [volume 정보 재구성](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/volumemanager/volume_manager.go), [emptyDir 속성](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/volume/emptydir/empty_dir.go), [최종 CRI mount 생성](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container.go), [고정 vendor 활성 판정](https://github.com/kubernetes/kubernetes/blob/v1.35.5/vendor/github.com/opencontainers/selinux/go-selinux/selinux_linux.go). [ClusterFirst DNS 생성](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/network/dns/dns.go).

## 실제 pilot 수행·경계

동일 승인의 기존 helper·node UID/boot·원래 kubelet PID/start ticks/실행 파일/cgroup/namespace를 대조하고 원래 pidfd를 읽기 전후 유지했다. configz와 원래 kubelet-root CPU possible/thermal 경로·resolver를 읽었다. AMD possible `0-15`·thermal16, ARM possible `0-19`·thermal0이며 host search는 양쪽 `.`다. 최종 읽기는 kernel에 selinuxfs 등록·원래 kubelet namespace의 selinuxfs mount·기본 selinuxfs 경로가 모두 없음을 확인했다. 비활성 상태를 독립 입력으로 공급했으며 LSM·AppArmor·SELinux 설정을 변경하지 않았다.

최종 SHA 확인 모듈7개는 기존 owner-root helper의 stdin 메모리에서만 사용했다. v565 후보의 보안·DNS·known mount 정책만 명시적 독립 입력으로 보정한 양 노드 pure 준비가 통과했다. AMD SHA `7833851d8044ef33677e1d943043048e7cfdf5f7b4837ecbcdbac28d21f5b258`, ARM `3b63e799545aed2eb19ff5e0d6294e86c7a13f91858a54ae37abb439b70656cb`다. 원래 actor/SELF는 CLOSED이며 이 읽기용 kubelet pidfd는 whole native lifetime이나 실행 권위가 아니다.

제품 image523/host557(payload705·source11/2) 영구 설치·RBAC·Secret·Pod·native/BPF/kubelet signal/GPU/DB 쓰기0이다. 공식 user API/CLI TLS·gp_api native DB TLS READ ONLY의 같은 Ready scope3/placement2/Draft1/policy2/Credit·중앙 group/예약/hold/authority/usage/ledger0·제품4/Secret/API·DB Pod/node/helper를 전후 확인했다. 보존35DB 시작/migrate·Unknown/Credit/slot 강제 해제0이다. fresh source TLS current·source CAS/FIRST/key/CNI 공급은 이번 수용0이다.

## 시험·검토·다음 작업

최종 관련13파일 **670 수집/실행/통과**(신규63·JUnit235.219초·pytest235.38초·경고3·fail/error/skip0)이며 source1526·collection/JUnit case가 정확히 같다. 전체575파일 **16,472 수집만/전수 실행0**이다. 새 /tmp PostgreSQL fixture 종료·다른source1523/native70·SQL001..062/uv.lock63·원본11/동결45·서명 이력·직전34증거/private4808 보존을 확인했다. 최종 정적/문서/비밀 검토는 연결된 검증 JSON에 기록한다.

신규 시험은 엄격한 입력/순서/범위/유효 SELinux bool·protobuf 필드 부재·no-IO·중앙/graph recipe·정책 덮어쓰기 거절·private custody/current 변화·동시 발행·새 프로세스 재전송/덮어쓰기 거절을 다룬다. 중앙/graph/native 권위는 TEST이며 실제 full CRI 요청·Allocate·GPU·반환 수용이 아니다. 초기196 통과와 보정 전662 통과/16,464 수집은 최종 소스 결과에 합산하지 않는다. 원래 guard를 낮추지 않고 최종 mount 변환 조건과 DNS 이름 경계를 보강했다. 최종 case 수와 JUnit·source·보존 검증은 연결된 JSON에 봉인한다.

다음 P1-O3는 완료한 resource/CDI/control/security/DNS/mount 작성기를 반복 확장하지 않는다. 실제 한정 Kubernetes/operator 자격 custody와 fresh original SELF/caller·manager/primary/kubelet 전 수명 → 한 coherent 공급/current → 공식 실제 group/Pod·full CRI/OCI·first whole/Owned·조건부 원복 → 실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 정산/다중 노드다. 그 뒤 같은 설치 P2 사용자/복구 → P3 운영/RC/최종 전수다. 같은 승인 재질의0이며 선택 기능으로 종료 조건을 늘리지 않는다.
