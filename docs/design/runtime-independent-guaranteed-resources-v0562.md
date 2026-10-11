# v0.562 — 실제 kubelet 입력의 독립 Guaranteed 자원 작성

기준 `f579bcf` / schema062. [현재 상태](status.md), [검증](../evidence/runtime-independent-guaranteed-resources-v0562-2026-10-12.json), [이전 준비](runtime-actual-pre-reservation-template-v0561.md)를 잇는다. P1-O3 후보의 resource 호환성 오류를 예약 전에 제거한다. 첫 GPU 실행·배포판 완료 기록이 아니다.

## 계약과 구현

기존 policy/compiler 모듈에 추가한 `guaranteed_resources`와 `prepare_resource_template`를 통해 독립 운영자 자원 입력을 작성한다. 새 profile·journal·source·권위·회계기 없이 기존 여섯 키 template, 네 빈 정책 slot, `--prepare`/실제 `--member` 후속 연결을 유지한다. 기존 일반 작성/완료/bound/Owned에 추가 기동 조건을 넣지 않는다.

지원 계약은 현재 pilot의 `v1.35.5+rke2r2`, cgroup-v2, CPU manager none, 100ms quota, MemoryQoS off, 단일 Guaranteed 컨테이너·overhead 없음·hugepage 요청 없음이다. 다른 계약을 자동으로 수용하지 않는다. 실제 사용자 resources/current Pod/권한/graph/native 심사는 원래 경로가 별도로 재검사한다. operator 입력·버전 문자열 자체는 권위가 아니다.

cpu/memory는 원래 allocation plan의 양의 정수다. shares는 정수 변환·kernel 상한을 적용하고 Sandbox에는 전체 CPU period/quota/memory를 작성한다. Create에는 그 중앙 결합 필드를 넣지 않고 shares·Guaranteed OOM `-997`·각 host hugepage의 zero limit만 작성한다. 10m 미만은 kubelet 최소 quota와 원래 중앙 exact quota가 달라 예약 전에 거절한다. [Kubernetes CPU 변환](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/cm/helpers_linux.go), [Guaranteed OOM 정책](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/qos/policy.go).

`singleProcessOOMKill`의 명시적 null은 true dereference와 같아 OOM-group을 추가하지 않는다. false일 때만 group kill을 작성한다. swap controller가 있을 때 Guaranteed NoSwap의 `memory.swap.max=0`을 Create에 작성한다. MemoryQoS·controller 여부를 없는 입력에서 추정하지 않는다. [Kubernetes Linux 자원 구현](https://github.com/kubernetes/kubernetes/blob/v1.35.5/pkg/kubelet/kuberuntime/kuberuntime_container_linux.go).

hugepage 이름은 실제 host directory 열거 순서를 유지한다. bytes로 동등한 중복·비정규 단위·power-of-two가 아닌 값·잘못된 타입/범위·누락/추가 키를 거절한다. upstream의 unsorted repeated 순서를 임의 정렬하지 않는다. [고정 의존 버전](https://github.com/kubernetes/kubernetes/blob/v1.35.5/go.mod), [cgroups v0.0.3의 hugepage 열거](https://github.com/opencontainers/cgroups/blob/v0.0.3/utils.go).

## 공식 운영 입력·발행

원래 operator template의 두 `linux.resources`가 **명시적으로 빈 dict**일 때만 작성한다. 이전 후보나 받은 CRI 정책을 자동 덮어쓰지 않는다. `--kubelet-resources`는 `--prepare`에서만 허용하며 facts도 기존 private regular/owner/0600/single-link/no-follow FD custody·strict JSON·current 검사에 포함한다. 발행은 기존 O_EXCL/fsync/원래 parent FD 방식이고 실패 후 기존 원문을 덮어쓰거나 재시작 채택하지 않는다.

```sh
python -I -B -m gpu_platform_agent.runtime_member_compile \
  --prepare --kubelet-resources /operator-private/kubelet-resources.json \
  --template /operator-private/template.json \
  --output /operator-private/prepared-template.json
```

facts 키는 `version`, `cgroup_version`, `cpu_manager_policy`, `cpu_cfs_quota`, `cpu_period_us`, `memory_qos`, `single_process_oom_kill`, `swap_controller_available`, `hugepage_sizes`다. 원래 관리 환경/configz/metric/host 입력을 독립적으로 확인한다. 실제 selector·Pod·binding·CID·기한을 이 파일에 넣지 않는다. 완료 출력도 중앙 현재 심사를 대체하지 않는다.

## 이번 실제 읽기·정적 검증

같은 승인 대상·subject·node UID/boot/helper를 대조한 뒤 기존 helper의 읽기 전용 exec를 사용했다. configz의 CPU none/100ms/CFS quota true와 두 노드의 실제 `MemoryQoS` metric 0, 원래 kubelet 신원·cgroup 및 controller를 확인했다. upstream 소스 참조와 실제 binary/CRI 사용자 실행 수용을 구분한다. 전체 received CRI/OCI 의미·byte equality는 아직 검증하지 않았다.

| 실제 노드 | hugepage 원래 열거 순서 | swap controller | OOM / OOM-group |
| --- | --- | --- | --- |
| workstation1 / amd64 | 2MB, 1GB | 있음 | -997 / 미작성 |
| spark-6bd6 / arm64 | 2MB, 32MB, 64KB, 1GB | 있음 | -997 / 미작성 |

최종 개발 소스의 pure 모듈5개를 hash 확인 후 stdin 메모리에서만 사용해 양 노드 owner-root 정적 준비를 검증했다. host/native 설치557 덮어쓰기·발행0이다. 이전 template의 나머지 입력은 복사했지만 원래 actor/SELF 세션은 이미 종료됐으므로 live caller나 lifetime을 주장하지 않는다. 다음 실제 기동은 fresh parent/namespace와 전 수명 원래 FD를 요구한다.

공식 사용자 TLS·gp_api native DB TLS READ ONLY에서 같은 Ready scope3/placement2/Draft1/policy2/Credit와 중앙 group/예약/hold/authority/usage/ledger0, 제품4/Secret/API·DB Pod/node/helper를 확인했다. source TLS current는 직전561의 결과이며 이번 새 수용으로 재표시하지 않는다. Pod/NetworkPolicy/host 생성·source CAS·key/CNI/capsule 재공급·kubelet signal/route·BPF·GPU·예약·DB 수동 변경·보존35DB 접촉·Unknown/Credit/slot 강제 해제0이다.

최종 관련8파일 **463 수집/실행/통과**(신규82·177.66초·경고2·fail/error/skip0·동일 source·collection/JUnit exact)다. 전체570파일 **16,256 수집만/전수 실행0**이다. 새 /tmp PostgreSQL fixture 종료·source1520 중 기존2/신규test1 외1517/native70·SQL/lock63·원본11/frozen45/서명 이력·직전 private4342 보존을 확인했다.

초기66·CLI 추가 전450·정수 경계 보강 전462 통과와 최초 CLI 회귀460통과/2시험 예외 오류는 최종에 합산하지 않는다. symlink OSError·중복 JSON ProtocolError의 기존 거절 예외에 시험 기대값을 맞췄고 제품 guard는 그대로다. 첫 readonly JSON tuple/list 비교 오류·잘못된 starttime 참조를 별도 label에서 수정했다. 최초 intent의 이전 hash에 대한 alias 표기 오류2도 불변 erratum으로 보존했고 최종 label은 detached 원문 SHA를 검증했다. guard 완화·과거 기록 수정0이다.

## 남은 조건·다음 개발과 시험

P1-O3의 **resource 작성은 구현**했지만 나머지 DNS/security/mount/CDI/OCI 호환·live operator/한정 Kubernetes TLS 자격 custody·fresh original SELF/manager-primary-kubelet lifetime·first whole/Owned는 남아 있다. 이미 완료한 resource 작성·source FIRST/설치 공급은 반복하지 않는다. 같은 scope3/placement2에서 남은 독립 정책/transport → 예약 전 전체 검사 → 공식 actual group/Pod → 조건부 원복 포함 실제 GPU → 독립 allocation/fence/raw/headACK/current/적격 반환 → 기존 비영 정산·다중 노드를 검증한다. 이어 같은 설치 P2 공식 사용자/복구와 P3 운영/runbook·RC/최종 전수다. 동일 승인 범위는 반복 질의하지 않고 변경분의 대상·권한·영향만 대조한다.
