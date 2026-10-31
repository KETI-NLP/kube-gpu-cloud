# 원래 native parent의 14cap 선언과 실제 bootstrap 준비 수용

2026-10-31 · 기준 `7f67513b` / v0.829 후속 / schema066.
[검증](../evidence/operating-native-parent-envelope-2026-10-31.json).

이번 증분은 정상 CNI/현재 API 경로 보정 다음의 실제 실행 연결이다.
제품의 기존 native 이미지/GPU parent 계약과 holder 선언의 불일치를 수정했다.
Spark는 실제 원래 bootstrap checkpoint·실행 전 Go child 이미지 준비·원래 정상 종료를
수용했다. workstation1은 다음 TLS template 계약에서 중단됐다.
**GPU 사용자 실행·Go activation/Run·LWS·중앙 예약/비영 정산·첫 배포판 수용은 아니다.**

## 실제 실패에서 확인한 계약 불일치

현재 cluster/node/helper/boot·기존 pilot·quota used0·기존3정책·현재 Draft/placement를
GET-only 대조했다. 완료한933/ceaac 설치·FIRST/cache/mount/quota·두 관측 이미지는 재사용했다.
종료된 이전 child/packet을 재사용하지 않고 새 pre-CID attempt/CREATE UID/Memory stage를 사용했다.
source/key/epoch/session·템플릿·중앙 회계는 유지했다.

첫 실제 시도는 기존13cap holder2와 현재 API exact egress2를 사용했다.
같은 holder 각각에서 Rancher/Kubernetes/제품 API TLS3peer를 **자격 전달 전에** 확인했다.
두 packet을 실제 한 번씩 전송했다. 첫 bootstrap 신원 확인과 cgroup view 진입은 통과했지만,
두 원래 exec 모두 `validate_execution_envelope(rootful-native-images-v1)`에서 실제 exit1이었다.
S1 journal·primary 연결·Go child 준비·activation·중앙 admission 전 실패였다.

기존 [이미지 메타데이터 계약](operating-image-native-preflight.md)은 daemon7cap과
GPU/native parent14cap을 구분한다. holder의 `NATIVE_CAPS`만 예전13cap에 머물러
원래 다른 group의 set-ID 메타데이터 보존에 필요한 **FSETID(bit4)**가 빠져 있었다.
이를 kubeconfig 권한 부족이나 GPU 드라이버 실패로 해석하지 않았다.

## 구현과 영향 범위

`runtime_installer_gpu_access.NATIVE_CAPS`에 FSETID만 추가했다.
정확한14개 이름/bit의 합이 기존 `GPU_ADMISSION_CAPS | execution_capabilities(NATIVE_IMAGES)`와
같음을 시험한다. native/daemon의 실제 E/P/B 검사와 Inh/Amb0·NNP1은 낮추지 않았다.
SETFCAP/BPF·임의 mask는 추가하지 않는다. daemon7과 parent14는 서로 대체되지 않는다.

새 `native_readback`은 기존 RuntimeClass/device/metadata/security 검증 후 정확한14개를 요구한다.
원래 `readback`/순수 `plan`의3cap 장치 관찰 입력은 유지하되 native 실행 권한으로 승격하지 않는다.
`OriginalInstallerTransport.current()`에서 이를 실행하므로3cap/옛13cap/과도하거나 중복된 선언은
**자식 Popen·launch intent·자격 전달 전** 거절된다. 원래 권한 재검사 전후의 UID/full-spec/
restart/image/RuntimeClass·CNI pin·같은 호출자/FD 경계는 그대로다.
옛 Pod의 권한을 고치거나 누락된 capability를 자동 추가하지 않는다.

실제 변경분은 이미 승인·문서화된 native-image FSETID와 GPU parent 권한의 합집합을
**새 자기 시험 Pod에만** 선언하는 것이었다. 기존13개 대비 추가는 FSETID 하나였다.
같은 두 노드·hostPID/Unconfined·RO host root/RW platform-parent·고정 mount·Memory256Mi·
NNP/RuntimeDefault·exact API 목적지를 유지했다. privileged/hostNetwork·새 host path·RBAC·
서비스/커널 설정·reset/driver/reboot/Rancher·DB/PVC/Unknown/Credit 변경은0이다.
이 선언은 메타데이터 작업의 필요한 권한이지 allocation/fence·사용자 실행 승인 공급자가 아니다.

## 새14cap 실제 시도와 다음 결함

실제13cap 자식2의 exit1과 자기4UID 정리·빈 stage/Pod mount 부재를 확인한 후,
다른 새 pre-CID attempt/실제 CREATE UID2로14cap 시도를 명시적으로 수행했다.
현재 placement/원래 설치 입력·server dry-run·same transport/capacity/observer preflight·
exact egress/TLS3peer를 다시 확인하고 단기 자격600초와 pair packet2를 전달했다.
이전 실패 packet/원래 owner를 채택하거나 자격 만료 시간을 늘리지 않았다.

두 노드 모두 실제14cap 검사를 통과했다.
Spark는 실제 제한 executor의 신원/허용·거절 심사·현재 scope/원래 manager/kubelet/primary와
native 입력을 확인하고 `NativeExecutionBootstrapRetained`를 같은 원래 pipe로 반환했다.
S1 metadata와 원래 미래 Go child의 이미지 준비가 예약 전에 완료됐고,
같은 port의 새 current poll에서도 activation/frontend attempt가 모두 false였다.
이 checkpoint는 원래 FD 생존·준비 단계이지 native allocation/fence/반환·정산 권위가 아니다.

workstation1은 `prepare_kubelet_template` → `runtime_member_create_policy.recipe`에서 실제 exit1이었다.
리더의 `program_fields.tls_server_name`은 유지되지만 native frame이 kubelet fields를 재작성하면서
TLS_ROOT mount를 지웠고, 일반 `user_kubelet_fields`는 scratch/hosts/termination만 생성했다.
최초 준비한 TLS template의 순수 검증만으로 이 **재작성 후** 계약을 검증하지 못했던 결함이다.
검사를 풀거나 TLS 없는 프로그램/worker 사양으로 리더를 대체하지 않았다.

한 노드 준비만으로 paired admission을 진행하지 않았다. 실제 사용자 실행·LWS·중앙 reserve는0이다.
Spark는 같은 원래 port로 명시적 close를1회 요청하고 followup
`NativeExecutionCredentialsClosed`와 **원래 exec exit0**을 확인했다.
원래 FD 종료·cgroup namespace 복원·임시 자격 제거는 true,
`no_runtime_attempt=true`, `no_S1_or_GPU_effects=false`, `normal_route_restoration_checked=false`였다.
준비된 S1 이력이 없었던 것처럼 표시하거나 실행 후 route 복구/물리 반환으로 주장하지 않는다.

두 시도 합계 자기 holder4/정책4만 원래 UID/RV로 정리했다.
원래3정책 UID/spec·quota spec/used0·pilot·중앙 Draft rev1/미예약을 유지했다.
노드 metadata-only readback은 자기 Pod mount/디렉터리 부재·빈 underlying stage를 확인했다.
Spark의 S1 journal은 readonly로 원래 header/head·operations0을 대조하고 **보존**했다.
이력/서명 원문·source/key·DB/Unknown/Credit을 삭제하거나 부재를 물리 반환으로 해석하지 않았다.

## 로컬 시험과 증거 수준

안정화한4,662 소스 SHA에서 관련27전체파일을 소스/별도 기존933 설치 각각
**902수집/902실행/902통과**, JUnit ID 일치·실패/오류/skip/잔여 TMP PG0·합산0으로 검증했다.
새20은14cap 이름/기존 mask 일치1·각 capability 누락14·3cap 관찰/native 분리1·
3cap/옛13cap/SETFCAP/중복의 Popen/intent 전 거절4다.
전체 **33,662는 수집만/전수 실행0**, 기존33,642 ID 보존·추가20이다.
Ruff/format3·원래 package map의 scoped mypy2·diff를 통과했다.
관련114 예비 통과는 최종902에 가산하지 않는다.

초기 로컬 직접 pytest 호출은 repo import 경로 누락으로 수집 오류2/실행0이었다.
기존 격리 runner로114/최종902를 실행했다. 실제 효과 전 로컬 계획에서 GPU annotation을
지운 실수와 TLS probe에서 다른 노드의 CA 파일 경로를 쓴 실수도 보존하고 원래 선언/노드별
CA로 수정했다. 검사/권한을 풀지 않았다. 입력이 `/dev/null`인 최초 로컬 호출자는
holder/native 생성0을 확인해 그 호출자/자기 tunnel만 명시적으로 종료하고 기록을 보존했다.
살아 있는 native owner를 종료·재구성하거나 timeout을 근거로 재시작한 것이 아니다.

audit330·직전291/이전198·184·288·781 SHA를 대조했다.
SQL001..066/uv.lock/원본11/동결45·933 payload SHA는 그대로이며 보존35DB 미접촉이다.
이미지 빌드/import·host prefix 재설치·Go 시험은0이다. **실제 Spark Go child 이미지 준비**와
Go 회귀 시험/실제 Go activation·GPU 사용자 실행은 구분한다.

## 다음 필수 개발·시험

P1-O3/R2의 바로 다음은 **리더 TLS_ROOT의 독립 선언을 kubelet template 재작성에도 보존**하는 수정이다.
기존 exact mount/readonly/빈 host_path·실제 Pod/Secret/UID/프로그램 심사를 낮추지 않고,
리더 TLS/worker 비TLS·누락/중복/외부 host_path/변조·원본 비변경·재작성 전체 계약 시험을 추가한다.
그 뒤 완료933 설치/FIRST/cache/mount/quota/관측 이미지·과거 S1을 재생성/채택하지 않고,
현재 권한/source/pin/공간과 새 명시적 installer attempt로 양쪽 원래 bootstrap/Go FD를 유지한다.
실제 member/GPU/LWS/사용자 TLS·독립 allocation/반환·raw/headACK/current/유실·재전송·재시작·
기존 비영 원자 정산·지원 다중노드 → 동일P2 공식 여정 → P3 배포/장애/복구/RC·최종 전수는 잔여다.
첫 배포판 미완료·physical_backing_verified=false다.
