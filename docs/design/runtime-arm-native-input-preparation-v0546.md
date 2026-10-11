# v0.546 — ARM native 실행 필수 입력 실제 준비

기준 `3393465` / v0.545 / schema062. [현재 상태](status.md)/[검증](../evidence/runtime-arm-native-input-preparation-v0546-2026-10-11.json). P1-O3의 이미 승인된 격리 pilot 범위에서 ARM 노드의 미공급 의존성을 준비했다. 제품 source1492·SQL/lock/native70 변경0·새 profile/journal/권위/회계기0·기존 중앙 usage/release·원장·Credit/current/CAS/멱등성/S1 경계 유지다.

## 대상·효과·원래 입력

실제 spark-6bd6/arm64 UID `3b7cf6ae-2634-45f6-9296-55f72f24035e`, boot `9758d236-4d56-4166-a689-39c9b4e8f1f4`다. host544 prefix `/var/lib/gpu-platform/runtime-pilot-bea9163d28b56364c13a7fce785b2fc7` / manifest SHA `ab3d8baee1f43e128df8cecc480315331751a2a2fb2e8a4675d71d8c1df77a96`를 재사용했다. 새 host capsule/user image 공급0·기존 ARM archive inode/full SHA와 old536 layout29를 보존했다.

공급 전 원래 helper의 RO 읽기로 신규 prefix pin·manifest/file45+manifest1·layout29·기존 capsule10+현재544=11·parent inode/device/기존 inventory·original link pin/mount를 확인했다. CNI 대상은 빈 상태·native keys 경로는 없었다. 원래 Canal config와 root0600 credential 및 ELF5(machine183)의 전체 SHA/inode/owner/mode/link를 확인했다. credential 원문은 출력하지 않았다. 정적 sleep/interpreter/native entry/shim pin은 실제 accepted caller incarnation/namespace나 native 권위가 아니다.

현재 Rancher private FD/subject·cluster/node UID/boot/helper·Ready scope 만료·제품4 UID/spec/Ready1을 효과 전후 확인했다. 승인 cap3/hostPID/AppArmor Unconfined/RO host root/RW exact platform-parent를 기존 system namespace 임시 CPU Pod1에 적용했다. 원래 ARM helper의 이미 cache된 image/imageID를 사용하고 host544 Python을 chroot로 실행했다. privileged/hostNetwork/SA automount/GPU0·기한1800초·임시 host script/stage/raw credential export0이다. Pod 생성 전에 label ingress/egress deny-all NetworkPolicy1을 설치했다. kubectl exec 관리 경로와 Pod의 workload network 격리는 구분한다.

기존 공식 prepare-cni는 원래 CNI 입력/prefix/manifest/디렉터리 pin을 검증해 loopback/calico/host-local/portmap/bandwidth ELF5와 config1만 새 prefix에 exclusive copy/fsync했다. 원래 Calico credential 경로는 유지·credential 복사0·CNI ADD/DEL/IPAM/cache/route 변경0이다. 독립 helper가 copied6/current original SHA를 확인한 뒤 기존 공식 prepare-native-keys가 keys0700에 서로 다른 raw32 journal seed2를 root0600/O_EXCL/full write/fsync로 생성했다. 원문은 host에만 보존·개발 호스트 전송0·journal/source credential/authority 생성0이다. 부분/기존 파일 덮어쓰기나 자동 채택·재실행0이다.

## 정리·독립 검증·제품 보존

Pod UID `80e5e62a-69fa-4e06-bd6b-c78a663d44d9` / NetworkPolicy UID `2b2500d2-2477-4cf5-b09f-5e1d299a4da9`에만 DeleteOptions UID precondition을 적용했다. Pod 부재 확인 뒤 정책 정리·마지막 GET-only로 둘의 부재를 확인했다. 키/CNI 원문은 보존한다. independent RO helper는 정리 전후 동일 native key metadata/loader/raw32 길이·copied6 full SHA·원래 CNI config/자격/ELF5·정적 실행 파일·capsule11/layout29/old layout29·원래 사용자 archive inode/full SHA·parent/link/mount를 재대조했다. Pod 부재나 키 생성은 물리 반환/lease/fence 권위가 아니다.

AMD 기존 material/source ID4 revision9는 설치된 원래 loader와 공식 TLS current로 재확인·registered public result는545와 exact·회전/새 source0이다. ARM allocation/release source 준비는 아직0이며 AMD source259 전체 host 원문의 이번 전수 재읽기라고 표시하지 않는다. 제품4/Secret hash/API·DB Pod·양 node UID/boot/helper 전후 유지다. 기존545 token을 재사용한 공식 TLS API/CLI 사용자 Draft1/placement1/Ready scope5/policy2/Credit는 공급 후와 직전545 공식 읽기에 대조했다. balance.as_of만 읽기 시각 전진·새 token0·이번 공급 전 공식 사용자 읽기라고 표시0다. scope 만료 `2026-10-11T15:08:20.940314Z` 연장0이다.

native daemon/kubelet 신호/원래 primary 교체/BPF/GPU/새 group/예약/Unknown/수동 SQL0다. 보존35DB와 old product API/DB 접촉0·기존 scope snapshot의 old namespace UID metadata GET-only는 별도 구분한다.

## CDI 실제 설정과 다음 구현의 근거

GET-only로 nvidia-device-plugin-daemonset UID/spec 및 image v0.19.2의 설정 `DEVICE_LIST_STRATEGY=cdi-annotations,cdi-cri`, `DEVICE_ID_STRATEGY=uuid`, `PASS_DEVICE_SPECS=true`를 확인했다. 동일 image를 사용하는 GFD/MPS DaemonSet은 별도 역할이며 실제 GPU allocator3개라고 표시하지 않는다. 관련 entrypoint ConfigMap UID/data SHA를 보존·DaemonSet/ConfigMap 변경0·실제 사용자 Create packet 수신/할당 관측0이다.

[해당 NVIDIA 구현](https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.19.2/internal/plugin/server.go)은 CDI-enabled 응답에 새 request UUID와 qualified device 이름을 넣고, CDI-only 경로에서는 envvar/device-spec 분기 전에 반환한다. [그 버전의 의존성](https://raw.githubusercontent.com/NVIDIA/k8s-device-plugin/v0.19.2/go.mod)에 지정된 [CDI v1.1.0 annotation 구현](https://raw.githubusercontent.com/cncf-tags/container-device-interface/v1.1.0/pkg/cdi/annotations.go)은 plugin 이름과 request ID로 annotation key를 만들고 device 목록을 value로 사용한다. 이는 소스 기반의 호환성 판단이며 실제 미래 wire 증거가 아니다. NVIDIA_VISIBLE_DEVICES를 넣어야 한다고 추정하거나 클러스터 plugin 설정을 바꾸지 않는다.

기존 frozen CRI proto의 정확한 필드명은 `CDI_devices`(ContainerConfig17)이며 이미 descriptor/opaque가 이를 보존한다. 소문자 검색 미발견을 프로토콜 미지원으로 해석하지 않는다. 현재 opaque 비교는 annotation도 exact하게 보존하므로 무작위 request UUID를 독립 고정 packet으로 예측할 수 없다. 다음 구현은 독립 승인된 GPU/device 목록과 일치하는 닫힌 UUID annotation 비교만 추가하고 실제 전체 incoming wire/S1/current/native/권한/회계 경계를 보존해야 한다. 임의 prefix 삭제·수신 목록 자체 승인·추가 권한·중복 회계기0이다.

## 시험·실패·보존

최종 관련10파일464 수집/실행/통과·fail/error/skip0·신규0·경고2·60.82초·같은 source1492/고유 case/collection-JUnit exact다. 공식 native key/CNI/layout/content/whole/CRI/Create/sandbox/independent preflight/member resolution의 실패·경쟁·재시작 회귀다. 전체559파일15,779 수집만/전수 실행0·새 /tmp PostgreSQL fixture 종료/자체 잔존0이다. 전체 RC 회귀는 소스 고정 후 수행한다.

잘못된 시험 파일명 첫 수집 exit4/실행0·첫 RO exec URI414 실행 전 거절·private wrapper 변환 순서 assertion(클러스터 실행 전)을 보존했다. 실제 공급 실패/재실행으로 표시하지 않으며 시험 통과에 합산0이다. RO 코드는 small launcher의 stdin에 전달해 새 label로 실행했다. 최종 private 검토는 초안 hash를 고정한 감사 스크립트의 후속 수정도 거절했다. 원래 감사 bytes를 복원하고 새 불변 wrapper/output label로 최종 검토했으며 실패 metadata/검사 로그는 보존·제품 guard/소스 변경0이다. SQL001..062/uv.lock63/native70/원본11/frozen45/서명 이력·직전14 evidence/private1792를 hash 대조했다. 공개 증거에는 private 경로/크기/SHA만 포함·raw key/token/개인 자격을 커밋하지 않는다. static 검사 결과는 evidence.static_review를 따른다.

## 다음 필수 개발·시험

다음 P1-O3 개발·시험은 실제 CDI-only(annotations+CRI) 설정에 맞는 독립 Create 검증 연결이다. 독립 승인 device 목록과 일치하는 UUID annotation만 비교하고 원래 전체 wire/S1/current/native·중앙 usage/release·원장·Credit를 유지한다. 이어 ARM source/infrastructure·원래 caller incarnation·한 retained original manager/primary/kubelet FD와 조건부 원복→공식 actual group/Pod selector→checked first whole/Owned→실제 GPU·독립 allocation/fence/raw/headACK/current·적격 반환·비영 정산/다중 노드다. 동일 설치 P2 사용자·복구→P3 운영/RC/최종 전수 실행 순서와 첫 배포판 종료 조건을 유지한다. first whole/GPU/반환/비영 정산/첫 배포판 미완료다. 이미 준비한 CNI/키/이미지/source9를 다시 공급·회전하지 않고 같은 승인 재질의0·효과 직전 current/권한/UID/boot/feature와 실제 CNI/IPAM/log/cache/route 영향 재검사다. fixture/GET/ACK/Pod 부재를 권위로 해석·Unknown/Credit/slot 강제 해제·새 프로젝트 우회·선택 기능/종료 조건 축소0이다.
