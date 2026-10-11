# 최초 native journal 키 준비 — v0.543

기준 `d2e718f` / v0.542 / schema062. [현재 상태](status.md), [수정계획](release-simplification-revision-plan.md), [검증 기록](../evidence/runtime-native-journal-key-preparation-v0543-2026-10-11.json)을 함께 본다.

## 계약·구현

P1-O3의 기존 sandbox/GPU native journal은 `runtime_bootstrap.key_at`의 raw32 입력을 사용한다. allocation/fence/deadline/physical-release source 키나 OIDC/Rancher 자격을 재사용하지 않는다. 기존 공식 offline installer에 명시적 `prepare-native-keys --prefix ... --manifest-sha256 ... --prefix-pin-json ...` 명령을 추가했다. 일반 설치·prepare-layout·prepare-cni의 동작은 그대로이며 새 profile/journal/API/회계기를 만들지 않는다.

원래 prefix/manifest FD를 유지하고 root0700 pin·manifest SHA·선언된 capsule 파일 전체의 owner/mode/size/inode/bytes SHA를 검사한다. 생성 전후와 각 파일 생성 사이에 원래 신원을 재검사한다. `keys`0700 디렉터리를 exclusive mkdir하고 서로 다른 CSPRNG raw32를 `sandbox.key`, `gpu.key`0600에 원래 directory FD/O_EXCL/NOFOLLOW/full write/fsync로 쓴다. 반환 전 두 파일을 다시 대조한다. 출력은 path/pin/size/SHA뿐이며 raw/hex seed를 출력·전송하지 않는다. host 모드는 real/effective root와 기존 architecture/Python/glibc 검사를 요구한다. 테스트용 staging destination은 CLI에 노출하지 않는다.

기존·부분 디렉터리/파일/link/FIFO는 보존·자동 채택/overwrite/retry/rotation하지 않는다. 중간 entropy/write/fsync/current 실패는 성공으로 표시하지 않고 남은 원문을 보존한다. 완성 키를 이용하는 기존 bootstrap은 별도 현재성·원래 실행·권한/native 검사를 계속 수행한다. 키 생성은 journal 생성·source 등록·S1·GPU allocation/fence/반환·Credit 정산 권위가 아니다. 기존 layout29 및 중앙 usage/release·원장·Credit·CAS·멱등성·불변 이력·원자 감사는 변경하지 않는다.

## 시험·실제 pilot

신규28은 raw32/독립성/mode·기존 key loader/Ed25519 형식·비밀 없는 metadata 출력, 잘못된 prefix/hash/pin, 기존/부분/link/FIFO의 새 프로세스 거절, entropy/write/fsync 부분 실패, 32 경쟁 단일 승자, prefix/manifest/keys/capsule bytes/inode/mode 변경 및 두 번째 생성 중 첫 키 변경의 거절이다. 최종 관련11파일 **348 수집/실행/통과**·fail/error/skip0·경고2·139.11초·최종 source/고유 case/collection-JUnit exact다. 전체559파일 **15,779 수집만/전수 실행0**이다. 초기 집중24/보강28은 중복 합산하지 않는다. 존재하지 않는 시험 경로의 수집 exit4/실행0을 보존·성공 합산0이다.

실제 기존 Rancher 자격·동일 격리 system namespace·승인된 3-cap/hostPID/Unconfined/RO host root/RW exact `/var/lib/gpu-platform` 범위다. 임시 CPU Pod1/deny-all 정책1만 생성하고 AMD host536 prefix의 `keys`0700·파일2개0600/raw32를 처음 만들었다. 제품 rollout·RBAC·privileged·hostNetwork·source CAS·CNI ADD/DEL·native daemon/GPU·kubelet 신호·BPF·수동 DB/보존35DB/old pilot 접촉0이다. 원문 키를 개발 호스트에 가져오지 않았다. 독립 RO helper에서 기존 loader 호환과 같은 inode/SHA를 확인하고 원래 UID 정리 후 다시 확인했다. 키는 보존하며 Pod 부재를 GPU 반환으로 해석하지 않는다.

실제 source4/revision8의 공식 TLS GET·CNI6/원본 Calico 자격/layout29·원문 source231·capsule45+manifest1·anchor `/usr/bin/sleep`·native CLI shebang/실제 interpreter executable/shim file pin을 대조했다. caller의 실제 원래 parent/자식 incarnation·namespace/PID/argv는 아직 수용하지 않았다. kubelet executable이나 진단 helper namespace를 미래 caller 정책으로 채택하지 않는다. static 파일 pin은 실행 권위가 아니며 필요한 새 coherent 설치 후 다시 검사한다.

제품4 UID/spec/Ready1·API/DB Pod/Secret hash·두 node UID/boot/helper 전후 유지·양 노드 configz·AMD payload metadata697/device mapping1/CDI3를 확인했다. 이번 공식 사용자/Credit TLS API 검사0·새 fixture token0·source 자격 회전0·scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다. 첫 deny-all dry-run은 서버의 empty-list 생략으로 대조 실패·자원 생성0이었다. 빈 배열 대신 명시적 Ingress/Egress policyTypes와 규칙 부재의 동일 deny-all 표현으로 보정·실패 원문 보존·제품 guard 완화0이다.

## 다음 개발·시험

P1-O3 남은 독립 Create fixed policy/native CRI·원래 infrastructure PID1/FD lease·실제 caller incarnation 입력을 완성한다. 이미 공급한 원문/CNI/layout/키는 다시 만들지 않는다. 필요한 code539..543 coherent offline/source current 연결→공식 actual group/Pod selector·한 retained original manager/primary/kubelet FD·조건부 원복→checked first whole/Owned 순서다. 효과 직전 현재 권한/source/scope/UID/boot/primary feature·CNI credential/IPAM/log/cache/route/NP 영향과 기존 승인을 대조·같은 범위 재승인 요청/준비 전 SELF probe/Unknown0이다.

이어 ARM CNI·실제 GPU·독립 allocation/fence/raw/headACK/current·적격 물리 반환·기존 중앙 비영 정산/다중 노드→동일 설치 P2 공식 사용자/복구→P3 운영/RC/전수 실행이다. image523/host536/source8 유지·이번 명령은 hash 확인 후 host 메모리 실행이며 coherent code539..543 설치·first whole/Owned/GPU/반환/정산·첫 배포판은 미완료다. timeout/fixture/ACK/API404/Pod 종료의 권위 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.
