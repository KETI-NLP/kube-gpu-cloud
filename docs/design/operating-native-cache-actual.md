# 두 실제 노드의 오프라인 설치와 native 이미지 캐시 수용

기준: `86aaf9ed7f82ee28dacde7ca637f3ba4d555565c`, v0.829 후속, schema066.
날짜: 2026-10-31. [검증 기록](../evidence/operating-native-cache-actual-2026-10-31.json).
직전 [메타데이터·총량 구현](operating-image-native-preflight.md)을 실제 개발 클러스터에 적용한 증분이다.
제품·script·TEST 코드는 바꾸지 않았다. 첫 배포판 전체 완료 기록은 아니다.

## 이번에 실제로 끝낸 범위

workstation1(amd64/TITAN RTX)과 spark-6bd6(arm64/GB10)에 같은 930파일 제품을 새 전용 prefix로 설치했다.
각 노드에서 원래 45입력의 bytes/mode, 설치 payload 930파일, CLI 27개와 기존 설치 manifest를 대조했다.
새 prefix는 `/var/lib/gpu-platform/runtime-pilot-cbf579f8ba4fe8bfe5d614d05907b328`이다.
기존 `18c45577…` 설치를 덮거나 중앙 `41b8353f…`·gateway `fa36542f…`·단일 worker를 전환하지 않았다.

각 아키텍처의 원래 NVIDIA PyTorch 이미지와 pause 이미지, 총 4개 이미지의 최종 rootfs를 만들고,
같은 설치 shim과 공식 containerd 2.2.3 native/content/metadata API로 등록했다.
중간 압축 layer 재복사 없이 원래 ref/config/diffID/ChainID와 UID/GID/mode/set-ID/xattr/mtime를 유지한다.
새 프로세스로 원본 OCI와 실제 파일 전체를 다시 검사했다. AMD는 기존 제품 API, ARM은 **수정하지 않은 기존 cache CLI의 `check`**를 사용했다.
검사 중 private cache metadata와 임시 view를 작성·정리한다. 따라서 재검사를 GET-only 또는 host 무변경으로 표시하지 않는다.

최종 상태는 `OfflineImageCacheVerifiedNotAdmitted`다. 캐시 검증은 실행 승인도, 관측 source의 head/ACK도 아니다.
실제 daemon 7cap, GPU parent 14cap, native active 복사, GPU 계산, 사용자 LWS, 중앙 정산은 이번에 실행하지 않았다.
`physical_backing_verified=false`이며 cache ACK를 allocation/fence/release 권위로 사용하지 않는다.

## 환경·권한·실패 처리

실제 쓰기 전 기존 kubeconfig의 현재 주체, namespace·node·helper UID/boot, 기존 pilot 상태와 영향을 대조했다.
설치 Pod는 hostPID/hostNetwork/hostIPC=false, SA token 없음, rootfs/host root 읽기 전용,
platform parent만 RW, deny-all NetworkPolicy, AppArmor Unconfined, 요청 capability는 SYS_CHROOT와 native-image 7개다.
이 **8개 요청**을 실제 daemon 7cap 또는 GPU parent 14cap 동작의 증거로 확대하지 않는다.
새 RBAC·namespace quota·노드 설정·서비스·GPU reset·driver·재부팅 변경은 없었다.

병렬 설치 시 ARM Pod 생성은 기존 2CPU/2Gi quota로 거절됐다. 실제 Pod 부재와 서버 dry-run 거절을 보존하고,
AMD 작업의 알려진 UID 정리가 끝난 뒤 ARM을 순차 실행했다. quota나 RBAC를 늘리지 않았다.
완료 응답을 기다리는 동안 같은 exec 세션을 유지했다. 단순 timeout이나 sandbox 밖 PID 미관측으로 재실행하지 않았다.
초기 사전검사의 옛 installer SHA, Kubernetes가 생략하는 `readOnly:false` 표현 차이는 비공개 실행기에서 보정했다.
제품 검사 완화나 실제 GPU 실패로 해석하지 않았다.

두 설치 Pod와 두 NetworkPolicy, 총 4개 객체를 알려진 UID 조건으로 정리하고 실제 부재를 확인했다.
원본 archive·새 설치·완료 cache·private 증거는 보존했다. Pod 부재는 물리 GPU 반환 증거가 아니다.

## 디스크 수용과 복구

양 노드의 실제 kubelet 설정은 `nodefs.available=5%`, `imagefs.available=5%`다. 이를 낮추지 않았다.
AMD root에는 사용할 일반 추가 데이터 FS가 없었다. 기존 DB/archive PVC를 전용 이미지 저장소로 전용하지 않았다.
설치된 파일·symlink가 cache에 의존하지 않는지, 원본 artifact/manifest hash가 같은지 확인한 뒤,
고정된 공식 uv의 `cache clean`으로 **재생성 가능한 옛 다운로드 cache 27개**만 비웠다.
대상 allocated bytes 합계는 2,312,024,064였다. 원본 wheelhouse/archive/binary/key/journal/source와 기존 설치는 보존했다.
필요하면 보존한 원래 wheelhouse로 다운로드 cache를 다시 만들 수 있다. 넓은 경로 삭제나 보존35DB 접근은 없었다.

설치 후 예산은 앞으로 필요한 active 이미지 1사본씩 + 실제 FS의 5% floor + 512MiB 여유 + 향후 operator 128MiB다.
이미 설치된 capsule을 현재 available에서 다시 차감하지 않는다. 최종 관측에서 두 노드 모두 이 계획이 들어갔다.
이는 관측 시점의 계획이며 공간 예약·물리 사용량 상한·동시 변경 보장은 아니다. 다음 실제 효과 직전에 다시 검사한다.

공개 공급물은 backup의 `.local/release-native-cache-offline-cbf579f8ba4f/`에 보존했다.
원래 7개 공개 파일의 `delivery.json`은 그대로 두고, 기존 공식 cache CLI 1개와 별도 `cache-operator.json`을 추가했다.
총 공개 artifact 8개/manifest 2개이며 자격·키·DB dump는 포함하지 않는다. `/tmp` 삭제에만 의존하는 전달물이 아니다.
재설치·cache seed를 반복하지 말고 기존 manifest/identity와 공식 `check`/`recover` 계약을 먼저 확인한다.
캐시 복구로 살아 있는 native owner나 GPU 권한을 채택하지 않는다. 자동 GC·자동 prefix 삭제도 하지 않는다.

## 시험과 증거 수준

이번 증분의 pytest 실행은 **0개**다. 실제 두 노드의 설치·각 이미지 2개 준비·새 프로세스 재검사와 UID 정리를 수용했다.
SQL001..066, uv.lock, 원본11, 동결45와 직전 private audit 163참조 SHA를 재대조했다.
중앙 PostgreSQL·원장·Credit·Unknown·source epoch/head를 변경하지 않았고 PostgreSQL을 시작하지 않았다.
이번 private audit은 128참조를 봉인했으며 SHA는 검증 JSON에 기록했다. 공개 문서에는 자격이나 원문을 싣지 않는다.

동일 코드의 직전 회귀 이력은 관련 1,624 수집/실행/통과와 별도 설치환경 1,624 수집/실행/통과다. 합산하지 않는다.
Go race 297/297, daemonport 일반 137/137 역시 직전 이력이다.
전체 33,209는 수집 이력이며 이번 또는 최신 RC의 전체 통과 수가 아니다.

## 다음 필수 P1-O3/R2

코드 조사에서 기존 observer preflight와 reserve 전 route/bootstrap barrier는 이미 구현돼 있음을 확인했다.
이를 다시 만들지 않는다. 남은 문제는 **실제 member에 묶인 child의 이미지 전체 검사가 아직 예약 후에 있다는 점**이다.
`runtime_gpu_host_execution.py`의 `SandboxImageApproval.from_archive` 호출과
`runtime_kubelet_command.py`·`runtime_kubelet_manager.py`의 child 시작 순서를 연결해 보정해야 한다.
중앙 `policy.py`는 start window를 30초로 정하고, group deadline은 start_before + remaining_ms다.
큰 이미지 검사가 시작 창을 넘길 위험은 코드 조사 결과다. 실제 GPU timeout 시험이 발생했다고 보고하지 않는다.

다음 구현·시험 묶음은 원래 실행 프로세스에서 full image/static 준비를 reserve 전에 끝내고 원래 객체·live FD를 유지한 뒤,
실제 member binding과 현재 권한·원문 pin·NRI·현재 Group을 다시 확인하도록 연결하는 것이다.
다른 프로세스의 직렬화된 긍정 판정, 가짜 Group ID, cache ACK로 권위를 대체하거나 시간 제한을 늘리지 않는다.
예약 전 실패/완료 응답 유실·이미지 변경·권한 철회·경쟁·child 재시작에서 무할당/기존 CAS·이력 보존을 시험해야 한다.

이후 완전 operating-v4 template·제한 executor GET·원래 FD 경로에서 같은 실제 GPU/LWS/TLS 실행,
raw/archive/headACK/current·유실/재전송/재시작, 기존 원자 usage/release·원장·Credit 정산/claim과 지원 다중노드를 검증한다.
그 다음 동일 P2 설치/사용자 여정 → P3 설치·복구·운영/RC 수용 → 고정된 최신 소스 전체 회귀로 종료한다.
선택 UI·새 GPU·driver 교체·Rancher 이동·새 회계기·Unknown 강제 회수를 종료 조건에 추가하지 않는다.
