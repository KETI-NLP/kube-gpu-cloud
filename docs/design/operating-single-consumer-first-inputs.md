# 실제 단일 user worker 전환과 양 노드 FIRST 파일 준비

2026-10-30 · 기준 `8f250983337c74544431626ad6c5c4b22ce04bc4` · v0.829 후속 / schema066 유지.
[검증](../evidence/operating-single-consumer-first-inputs-2026-10-30.json) · [현재 상태](status.md) ·
[같은 TLS Draft/위치 승인](operating-gateway-scoped-placement.md).

## 이번 완료 범위

새 제품 기능이나 회계기를 추가하지 않고 기존 구현을 실제 pilot에 연결한 운영 수용 증분이다.
제품·공개 script·TEST·SQL·설치 image는 변경하지 않았다. 최신 source의 기존 공식 CLI로 실행 준비를 수행했다.
웹 UI·HA·새 GPU 지원이나 드라이버 변경을 추가하지 않는다.

1. 같은 DB를 보던 구 user-serving-worker 하나를 유휴 상태에서 UID/RV/replica CAS로1→0 전환했다.
   전용 gateway worker1만 해당 사용자 실행의 소비자로 남겼다. 다른 중앙 API/worker·DB/PVC/archive는 변경하지 않았다.
2. 원래 중앙 API 안에서 runtime 권한·관련 계약8모듈 SHA가 현재 source와 같음을 확인했다.
   이 읽기는 실제 Group 권한/전체 gateway v2 수용이 아니다. 추측에 따른 중앙 rollout은 수행하지 않았다.
3. 같은18c host 설치의 양 노드에 기존 공식 FIRST layout29·빈 native root·독립 native journal seed2·원래 CNI6파일을 준비했다.
   별도 RO helper로 원래45artifact·새8파일과 기존/현재 source 이력을 대조했다.

실제 GPU·사용자 LWS·기존 중앙 정산·정산 후 claim은 아직 실행하지 않았다.

## 단일 소비자 전환과 복구 경계

구 대상은 `gpu-platform-pilot-release-v0829/gpu-platform-user-serving-worker`,
Deployment UID `75b87753-e796-48fd-a87d-837bd3cfa5df`다.
현재 generation2·replica0이며 원래 spec은 replica 외 모두 같다. 원래 Pod의 종료/부재도 관측했다.
새 gateway의 user worker UID `37125a8a-699d-4363-8bce-cb94188b4520`는 같은 image/Ready/재시작0이다.
같은 gateway API UID·원래 중앙 API UID·두 node/helper UID/boot도 유지한다.

전환 전·직전·후·최종에 새 installed worker 역할의 기존 repository로 active group 후보0을 읽었다.
claim/reconcile/dispatch나 임의 SQL을 호출하지 않았다. 서버 dry-run으로 다른 UID·RV·replica test3거절과 정상 patch1성공을 확인한 뒤,
원래 UID·현재 resourceVersion·replica1을 JSON Patch `test`로 고정한 **단회** Scale mutation을 수행했다.
replica0의 Scale 응답에서 필드가 생략될 수 있으므로 원래 Deployment.spec과 status 및 Pod 부재를 독립 확인했다.
후보0/Pod 종료를 GPU 반환·fence·정산 근거로 사용하지 않는다.

과거 metadata 검사기를 느슨하게 바꾸지 않았다. 이번 불변 Scale intent/응답/관측에 고정한 UID·generation2·ready0만
새 현재 검사에서 허용하고 나머지 원래 spec/image/UID/boot와 gateway 봉인은 계속 검사한다.
다음 실행은 이번 현재 기준을 사용한다. 예전 구 worker Ready1 조건을 맞추려고 다시 켜지 않는다.

원래 replica1/spec은 복구 비교용으로 보존했다. 다만 현재 v2 실행 중 구 catalog worker를 자동 복원하면
잘못된 health reconciliation으로 실행을 중지시킬 수 있다. 복구는 먼저 원래 실행/명령 상태와 적합한 소비자를 확인하고,
서로 다른 catalog의 두 worker가 동시에 같은 사용자 실행을 처리하지 않도록 현재 UID/RV CAS로 명시적으로 수행한다.
단순 timeout·Pod404·재시작으로 명령/Unknown·Credit을 정리하거나 새 owner를 채택하지 않는다.

## 같은 host 설치의 공식 FIRST 준비 순서

대상은 workstation1(amd64)·Spark(arm64)의 기존 prefix
`/var/lib/gpu-platform/runtime-pilot-18c45577445c77bdb2f030af379985ca`다.
manifest SHA는 workstation1 `884ba9113507276e30dbcc37d358a425cc46658eb5e987e241b0fded1f6322f7`,
Spark `79cb5b6a5df20efe01f4675255918907d4cbc8bdcd9c8f91f2582a0bf2045d35`로 유지했다.
새 prefix 설치나 source/epoch 회전을 하지 않았다.

이전 읽기는 `state/native-runc` 부재만 관측했다. 이번 독립 읽기에서 그 부모 `state` 자체도 없음을 확인했다.
이는 설치를 재시도할 이유가 아니라 아직 실행하지 않은 기존 **최초 layout 준비** 단계다.
임의 `mkdir -p`·기존 디렉터리 채택·chmod 복구 대신 아래 공식 명령을 한 번씩 수행했다.
인자 pin은 현재의 독립 RO 조회에서 얻으며 TEST/역사적 값으로 대체하지 않는다.

| 기존 공식 명령 | 실제 효과와 원래 gate |
| --- | --- |
| `install_runtime_pilot_inputs.py prepare-layout` | prefix/manifest/전체 artifact·runtime config 검사 후29개 고정0700 빈 디렉터리 최초 생성·fsync·원래 pin 기록 |
| `prepare_runtime_native_root.py` | 별도 RO helper가 읽은 state parent pin/boot/manifest를 고정해 빈 `state/native-runc`0700 하나 최초 생성 |
| `install_runtime_pilot_inputs.py prepare-native-keys` | `keys`0700과 서로 다른 sandbox/gpu native journal seed2개0600을 host에서만 생성; source 자격/등록/epoch는 생성·회전하지 않음 |
| `install_runtime_pilot_inputs.py prepare-cni` | 고정 원래 Canal config와 binary5개의 pin/SHA·ELF architecture 확인 후 cni subtree에6파일만 공급; CNI 실행/host network 변경0 |

기존/partial 경로·응답 유실 뒤에는 이 생성 명령을 재발행하거나 소실된 FD를 재구성하지 않는다.
최초 준비 영수증은 파일/디렉터리 이력일 뿐 원래 live FD custody·Root 소유권·GPU allocation/fence가 아니다.
뒤의 원래 bootstrap은 현재 파일과 실제 열린 lifetime FD를 독립 검사해야 한다.

CNI 원래 config는 `/etc/cni/net.d/10-canal.conflist`, binaries는 `/opt/cni/bin`의
loopback/calico/host-local/portmap/bandwidth다. 양 노드에서 공식 Canal shape와 같은 디렉터리의 kubeconfig 참조를 확인했다.
원래 `/etc/cni/net.d/calico-kubeconfig`는 host에서 streaming hash만 검사했고 raw credential을 출력·보관·복사·전송하지 않았다.
준비한 config는 계속 그 원래 경로를 참조한다. seed raw도 host 원래 private 경로 밖으로 내보내지 않았다.
binary/config 공급을 CNI 실행 또는 실제 group 네트워크 정책 수용으로 표시하지 않는다.

## 승인 범위 대조와 실제 결과

이미 승인된 같은 node·격리 system namespace·cached digest image·RO host root·RW platform-parent 범위를 사용했다.
FIRST layout/root용 임시 installer는 hostPID를 false로, capability를 SYS_CHROOT 하나로 줄였다.
native seed/CNI용은 RW mount도 원래 prefix 하나로 더 좁혔다. SYS_ADMIN/SYS_PTRACE·SAToken·GPU·egress는 요청하지 않았다.
각 installer는 deny-all NetworkPolicy·Never image pull·restart Never·CPU2/memory2Gi 기존 상한 안에서 직렬 실행했다.
기존 RBAC·node 설정·서비스·driver·GPU reset·daemon 기동은 변경/실행하지 않았다.

layout/root 단계 Pod2+정책2, seed/CNI 단계 Pod2+정책2, 총8임시 객체를 원래 UID 조건으로 정리·부재 확인했다.
빈 native root와 준비 파일은 보존한다. 별도 원래 RO helper에서 노드별 원래45artifact와 새8파일의 inode/mode/SHA를 확인했다.
기존/현재 source 이력은 workstation1의42+41=83파일, Spark의43+41=84파일이 원래 SHA와 같다.
새 source로 과거 Gap/Unknown을 증명하거나 native seed를 allocation/fence 권한으로 사용하지 않았다.

마지막 installed CLI11회는10성공·일반 사용자의 운영자 호출1예상거절이다.
같은 Draft1/Ready5/정책2/profile generation2·quota/Credit·옛 HTTP Draft/profile 이력을 유지했다.
own 임시 제품 JWT2는 같은 issuer/목적지에서만 사용 후 정리했고 Kubernetes 자격을 반출하지 않았다.
실행영역 Pod0/LWS0·실제 GPU/CNI 실행·원래 FD custody·정산/claim0이다.

## 시험·실패 이력·보존

같은4,577 source SHA의 관련9전체파일 **255수집/255실행/255통과**·신규0·실패/오류/skip0·경고2·새TMP PG pidfile0이다.
native root/layout/keys/CNI 공급의 변조·경쟁·partial·응답 유실·재시작 거절과 원래 bootstrap/driver/TLS 순서를 포함한다.
같은928/fa36542f offline 설치7wheel/31의존성 환경에서도 같은255개를 제품 source bridge 없이 재검증했다.
공개 operator scripts/TEST helper·개발 pytest 의존성만 별도로 사용했고 재검증/중간172·202개를255에 가산하지 않는다.
이번 전체 수집/전수 실행0이며 직전32,711은 collect-only 이력이다. 아직 RC가 아니므로 전수 성공으로 올리지 않는다.

예비 runner 문법 오류는 시험 진입 전이었다. 별도 host 읽기는 `state` 부재로 생성 전에 중단됐고,
CNI hash 조회의256MiB bound 요청은 기존 reader128MiB gate가 거절했다.
제품 gate를 바꾸지 않고 실제 최대 약70MB 파일에 허용 상한128MiB를 사용해 다시 읽었다.
성공한 Scale/layout/key/CNI 생성은 wrapper/read 오류 때문에 재발행하지 않았다. 실패/원문은 보존했다.

SQL001..066·uv.lock·원본11·동결45·직전 audit247참조 SHA를 보존·보존35DB 미접촉이다.
새 회계기·DB 수동 편집·Unknown/Credit/호출 slot 강제 해제는 없다.
이번 비공개 audit215참조 SHA는 `dbb4e76f7e05fb97cf1dbd98b776d21adee1fa2125eb847b9cd4fba332e108b8`이며,
원문은 `.local/regression-evidence/operating-consumer-bootstrap-20261030/`에 보존했다.

## 다음 필수 P1-O3/R2와 배포 수용

완료한 worker 전환·layout/native root/keys/CNI 공급·설치/초안/placement/회전을 반복하지 않는다.
같은 generation2/TLS Draft와 source4 revision2에 아래를 연결한다.

1. 현재 trusted bootstrap/template/manager·실제 자원/GPU mapping/CNI 입력과 원래 부모의 live FD custody를 구성한다.
   준비 파일을 열린 FD로 채택하지 않고 원래 `OriginalInstallerStartup`/`FirstPilotDriver` 경로를 사용한다.
   실제 Group의 현재 중앙 권한과 pre-grant operating policy/pin/NRI를 검증한다. 이번8모듈 SHA 일치는 그 검증을 대체하지 않는다.
2. 같은 두 노드의 실제 GPU/LWS·사용자 TLS·실제 groupID의 완전 runtime 네트워크 정책을 수용한다.
   같은 source/raw/archive/headACK/current·유실/재전송/재시작→독립 심사→기존 usage/release·원장·Credit 원자 정산→정산 후 claim을 확인한다.
3. 지원 다중노드 실행과 동일 설치 P2 사용자/제한 자격/중지·복구→P3 배포/장애·백업 복원/RPO-RTO/RC·최종 고정 전수를 완료한다.

운영 반환은 원래 device ownership 계약이며 `physical_backing_verified=False`다.
API404/Pod 종료/관측 누락/ACK·합성 fixture·이번 빈 경로를 GPU 물리 반환/fence/정산으로 해석하지 않는다. 첫 팀 배포판은 미완료다.
