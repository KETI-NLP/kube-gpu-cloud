# 실제 두 노드 설치·설치본 캐시 연결과 실행 공간 수용

## 현재 범위

P1-O3/R2의 `deab525c` 구현을 workstation1(TITAN RTX)과 Spark(GB10)의 새 전용 경로에 설치했다. 기준은 개발 v0.829 후속/DB schema066이다. 직전 [읽기 전용 보정](operating-viewless-cache.md)의 검증 공급물을 재사용했으며 제품·TEST 코드 변경이나 재빌드는 없다. [이번 검증](../evidence/operating-viewless-install-actual-2026-10-31.json)을 따른다.

양 노드의 설치 경로는 `/var/lib/gpu-platform/runtime-pilot-6bf3564ec55daf7713cfc13298860d2d`다. 각 45개 입력 bytes/mode·931개 payload·27개 console entry point와 원래 prefix/manifest pin을 검증했다. 실제 설치본의 Python과 같은 manifest에 고정된 shim으로 inventory/v2 및 원래 OCI/실제 rootfs 전체를 재검사했다.

| 실제 노드 | 설치 manifest SHA256 | 전체 cache check | 원래 이미지 |
| --- | --- | ---: | ---: |
| workstation1 | `8fd15f94d21e4e0a107bb5134fc66339be12af89901e8947448c25339813fb85` | 445.666초 | 2 |
| spark-6bd6 | `5a1807bfc022b69aa482e3d8f4a7456a9042219bd6b3d8af05623cc2a5cec60b` | 199.131초 | 2 |

이 시간은 완료 cache의 원본·파일 재검사 비용이며 GPU startup 시간이 아니다. 상태는 여전히 `OfflineImageCacheVerifiedNotAdmitted`다. 두 cache DB SHA와 root 주요 metadata, 원래 committed inode·archive pin, 설치 설정 bytes가 전후 같았다. View/lease/GC 생성·새 base 복사·GPU 호출·LWS 예약·정산은 하지 않았다. native/물리 반환 권위로 승격하지 않는다.

## 실제 영향과 승인 대조

현재 신원/권한, node/helper UID·containerID·restart/boot와 기존 pilot을 전후 확인했다. 기존 승인 범위의 설치 Pod는 hostPID=false·host root RO·platform parent만 RW·SA token 없음·deny-all·1GiB emptyDir·기존8cap이다. quota를 늘리지 않고 순차 설치했다.

전체 cache 읽기는 기존 hostPID helper에서 새 설치본 API로 수행했다. 설치 Pod2/정책2와 아래 파일 정리 Pod1/정책1은 모두 기록된 원래 UID 조건으로 삭제·부재 확인했다. 자기 임시 리소스 총6UID 정리이며 종료/부재를 GPU 반환 증거로 쓰지 않는다. RBAC/quota·driver·노드/서비스·중앙 DB/PVC/worker·source/키/journal·Unknown/Credit 변경 작업은 없다.

## 필요한 공간 확보와 복구

설치 전 두 노드 모두 설치만의 공간은 충분했으나 AMD의 향후 active 사본 전체 계획은 부족했다. 재생성 uv 다운로드 cache9곳을 다시 조사해 설치 파일 inode 분리·symlink confinement·nlink1·원래 manifest를 확인했다. 합계763,506,688B만으로는 당시 부족량858,677,658B를 해소할 수 없었다. 정리부터 무조건 실행하지 않았다.

대체된 자기 `ac45d4910a757d8c74794abcd12baaca` 후보 하나만 retirement했다. 이 후보는 실제 daemon 시작이 없었고 state/root/native/cni/keys/로그가 없으며 설치 tmp는 비어 있었다. 원래 prefix pin·manifest·45입력/931payload·파일 목록/owner/link와 프로세스 파일 참조0을 다시 대조했다. 이 검사는 **프로그램 정리 조건**이지 물리 GPU 반환 증명이 아니다.

원본 public capsule은 `.local/release-image-store-offline-ac45d4910a75/amd64-inputs.tar`에 남아 있다. 내부 manifest와 기존 설치 manifest SHA `c2fd62aa501f809f03e92bf3fbe67d523f09d5d9c095223171c7ce5f8c8e2658`이 정확히 같음을 확인했다. 원래 공개9artifact도 모두 재해시했다. 복구는 이 capsule로 새 설치/pin을 검증하는 절차이며 옛 inode나 live 권위를 재채택하는 것이 아니다.

파일 정리 Pod 권한은 기존8cap보다 줄인 SYS_CHROOT 하나다. 정확한 후보를 NOREPLACE rename한 뒤 동일 inode를 확인하고 fd-relative·symlink-safe 정리를 수행했다. regular6,056개/링크42개를 제거했으며 다른35개 기존 설치·현재 제품·원래930 cache는 보존했다. 키·journal·실행 데이터·DB는 삭제하지 않았다.

그 뒤 이 후보 cache를 제외한8개 중 필요한7곳만 hash-pinned 공식 `uv --offline cache clean`으로 정리했다. 매 단계 원래 입력 SHA와 inode/owner·링크·설치 파일 분리를 재검사했고 계획이 들어가는 즉시 중단했다. 과거27곳 정리는 재실행하지 않았다. 원본 wheelhouse/이미지와 설치 파일은 보존되어 다운로드 cache는 offline 재생성할 수 있다.

최종 관측은 다음과 같다. 5% floor·추가512MiB·향후 operator128MiB·원래 active 사본을 모두 포함했다.

| 노드 | available B | 전체 다음 계획 B | 결과 |
| --- | ---: | ---: | --- |
| workstation1 | 29,759,234,048 | 29,678,870,938 | 현재 들어감 |
| spark-6bd6 | 3,624,370,126,848 | 222,043,594,957 | 현재 들어감 |

공간 예약이나 미래 보장은 아니다. 다음 효과 직전과 작성 중 기존 검사를 다시 적용한다. floor나 30초 시작 창·60초 실행 제한을 낮추지 않았다.

## 시험·보존·감사

이번 제품/TEST 수정과 pytest 수집·실행은0이다. 직전 **같은 코드**의 관련/별도 설치 각각2,731통과·Go race334/일반137·전체33,295 collect-only는 이력이며 재실행 또는 합산하지 않는다.

파일 정리 전 실제 local/tmp fixture5개에서 NOREPLACE 원래 inode 보존, 기존 대상 비덮어쓰기, 하위/최상위 symlink 안전성과 형제 보존을 검증해5통과했다. 이는 유지보수 파일 동작 시험이며 GPU 권위·프로젝트 전체 회귀가 아니다.

SQL001..066·uv.lock·원본11·동결45·직전 감사188의 모든 참조와 새/옛 공개 전달물9개씩의 SHA를 대조했다. 보존35DB 접근은0이다. 새 감사111참조는 `.local/regression-evidence/operating-viewless-install-20261031/audit.json`, SHA256 `00a134cedc7c05f767d5c6a15050d9bd37c79bd5986dcbcd2e81caf329a98983`다.

## 다음 필수 개발·시험

새6bf의 첫 runtime layout/키/daemon 시도는 아직 소비하지 않았다. 실제 Go daemon의 start는 O_EXCL 로그와 원래 lifetime을 사용하므로 진단용으로 기동했다 닫는 방식으로 새 시도를 소모하지 않는다. 이번 완료 설치/캐시 검증·공간 정리를 반복하지 않는다.

다음은 새 prefix와 보존 image_store를 실제 operating-v4·사용자 LWS 경로에 연결하고 **같은 원래 creator/Go daemon/FD를 유지**하여 native active 복사·전체 startup을 검증하는 것이다. effect 전에 현재 제한 권한·실제 member/Group·source/pin·공간을 재검사한다. 닫은 image-only probe나 성공 JSON을 채택하거나 가짜 Group을 만들지 않는다.

이후 같은 실제GPU/LWS/TLS/raw/headACK/current·응답 유실/재전송/재시작·기존 usage/release·원장·Credit 원자정산과 지원 다중노드 → 동일P2 설치/공식 사용자 여정 → P3/RC·최종 고정 전수다. 기존 Gap을 소급 증명하거나 Unknown을 SQL/timeout으로 해제하지 않는다. 실제 GPU·native authority·정산·첫 배포판 완료는 아직 미수용이며 `physical_backing_verified=false`다.
