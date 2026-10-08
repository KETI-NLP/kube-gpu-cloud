# v0.458 — 독립 신규 설치의 네 authority source 실제 공급

## 기준과 결과

기준 `f086fd04ed6ca88bacde97c06c582a3a4d1f2e0a`/schema062다. 제품 source454·actual image/node455·신규 설치457을 유지했다.
[실제 증거](../evidence/runtime-independent-sources-v0458-2026-10-08.json)는 기존 installed 제품 CLI/중앙 API를 사용한 운영 증분이다. 제품/시험 구현 변경·신규 case0이다.
사용자 승인인 기존 pilot 보존·독립 신규 설치 수용을 적용했다. same-install은 새 설치 내부의 P1→P2→P3 연속 증거다.
기존 Unknown은 그대로이며 새 source로 과거 실행의 Gap을 소급 증명하지 않는다. 첫 배포판 전체 완료는 아니다.

## 실제 대상과 영향

새 제품NS `gpu-platform-pilot-release-v0457` UID `d3d9de5e-9e19-42fb-97f1-72c7bd901433`·별도 DB/PVC/issuer다.
작업NS는 기존 격리 `gpu-platform-pilot-system-v0201` UID `1d01e9a3-f032-4b42-bdb7-26fa31961818`다.
workstation1 UID `cc37d04e-4cc6-4613-b278-7b1f5ee6bea2`, boot `b75565e4-29cf-4559-a17b-90371d0f177d`·TITAN RTX UUID `GPU-4a80eb89-965d-e9f7-ec0f-a7727d94f789`/minor0을 현재 metadata로 확인했다.
이는 실제 allocation·driver/root/member 집행 증거가 아니다. spark-6bd6 node/boot/helper도 현재 scope 확인만 했으며 이번 변경0이다.

승인 hostPID/AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO host root/RW exact `/var/lib/gpu-platform` 조합을 재사용했다.
새 Pod1·그 Pod만 선택하는 새 API Service/Pod IP의 TCP8443 egress policy1을 만들었다. privileged/hostNetwork/GPU requests/SA token/NET/RBAC/global runtime 변경0이다.
새 material4개/source4개/public CA1개를 exact parent 아래에 최초 생성했다. 기존 S1/daemon/unit/native/kernel/cgroup/claim 변경0이다.
private coordinator는 current UID·권한·boot·helper·API/image/manifest를 전후 재검사하고 immutable intent를 기록한다. native driver·state authority·accountant가 아니다.

## 기존 제품 계약의 실제 적용

1. 현재 설치의 운영자 토큰을 stdin으로 전달하고 emptyDir0600에만 공급했다. 고정 CA/SNI/API IP로 OIDC me/project를 실제 확인했다.
2. 기존 `runtime_allocation_material`/`runtime_release_material --prepare`가 네 독립 키·source token·registration/principal을 만들었다. 디렉터리0700·파일0600·O_EXCL/nofollow/fsync다.
3. 기존 `--register`가 현재 admin 권한/프로젝트·CAS revision0·동일 idempotency key·원자 감사/immutable registration을 사용했다.
4. 동일 key/body/material로 각 등록 요청을 한 번 더 보냈다. 키/epoch/토큰 rotation이나 이전 source437 adoption이 없다.
5. 기존 allocation/release source_install `--initialize`로 빈 원문 outbox를 최초 준비했다. retained/ACK0·실행·정산·반환 bit false다.
6. 기존 loader를 existing mode로 다시 열어 current registration/catalog/빈 outbox·닫힌 key custody를 확인했다. live 프로세스의 파일 재개방이지 전체 host restart 수용이 아니다.
7. 새 API의 native DB TLS/password·gp_api READ ONLY repeatable-read로 source/registration/audit/idempotency 각4·중복0을 대조했다.

| capability | 새 source ID | 실제 상태 |
| --- | --- | --- |
| allocation_authority | 54dfaa88-67f6-4e09-9e99-43c593d71815 | 등록/replay/FIRST/current reopen·원문0 |
| launch_fence | 8e5cf258-48f6-4bdf-9187-c7f7f3fcfe49 | 등록/replay/FIRST/current reopen·원문0 |
| independent_deadline | f90c5175-deeb-4d90-b94a-e2062b58e16b | 등록/replay/FIRST/current reopen·원문0 |
| physical_release | 551d5885-db4a-42f6-9a21-a287590ed833 | 등록/replay/FIRST/current reopen·원문0 |

네 public key/token hash/principal은 서로 다르다. 공유 binding은 current node/boot/device/installed manifest/new namespace에 대한 **선언**이다.
등록/current auth는 출처 신원 수용이며 native allocation/fence/deadline/physical grant가 아니다. FIRST/catalog/ACK만으로 실행·정산·claim 해제를 허용하지 않는다.
새 중앙 session/snapshot/release fact/user workload/group/hold/reservation/usage/ledger는0이다. 실제 GPU·LWS 비영 정산은 아직 수행하지 않았다.

## 정리와 보존

원래 임시 Pod UID `9b798504-c594-44f3-94e1-a795440f24d1`·policy UID `06697c93-937c-4424-9bdd-3908d1136ff5`만 UID 조건부 삭제하고 부재를 확인했다.
emptyDir 운영자 복사본은 부재다. 네 material/source8개·public CA·원래 source4377파일 hash는 보존했다. host source private key/token 원문은 개발 호스트로 가져오지 않았다.
Kubernetes가 host parent 아래에 만든 stage mountpoint는 Pod 삭제 후 **빈/unmounted 디렉터리**로 남았다. 재귀 삭제하지 않았으며 secure erasure를 주장하지 않는다.
0755 parent에0700 전용 DirectoryPin을 적용한 최초 RO preflight 실패와 stage 완전 부재를 가정한 후검사 실패는 원래 terminal/log로 보존했다.
기존 BundleParentPin 및 실제 빈 mountpoint/자격 부재 계약으로 수정해 읽기 검사를 성공했다. 실패를 GPU/runtime 고장으로 해석하거나 성공 수에 합산하지 않는다.

기존 pilot8자원의 UID/full spec·Secret data hash·두 node/boot/helper가 동일하다. 11:31:17→11:40:55 UTC old 중앙 RO 공통 집계도 같다.
Unknown 예약·Credit hold1/기존 CreditExposureUncertain·usage/ledger0을 유지했다. 전체 DB의 모든 행 불변이나 외부 모든 원문 부재를 주장하지 않는다.
SQL001..062/lock63·original11/frozen45/native62·historical raw·직전457 private46 refs·고정 source1,369를 확인했다. 보존35DB 접촉0이다.

## 실제 시험과 미완료 조건

기존 material/allocation-FIRST/release-source/authority-transport 관련5파일 **348 수집/실행/통과**, 실패/오류/skip0·신규0·JUnit273.088초다.
실패·응답 유실·fsync·철회·경쟁·재개방 회귀는 새 /tmp PG/실제 로컬 SQLite/TLS/API를 쓴다. native/GPU 양성 identity는 TEST다.
actual source 공급·등록/replay/current/중앙 읽기는 별도 actual 증거이며 pytest 수에 합산하지 않는다. actual 응답 유실/전체 host restart는 이번에 검증하지 않았다.
이번 전체 수집/실행·installed pytest0이다. 이전482파일12,908은 수집만·실행0이다. 고정 RC 전체 회귀는 미완료다.

바로 다음 P1-O3는 새 설치의 실제 사용자 LWS/current scope·허용 이미지/명령/자원/저장소·signed first bootstrap/pre-pin/native v3 original custody와 이번 출처 연결이다.
이후 독립 실제 원문/head-ACK/현재성·root/member/GPU 철회/재시작/VMM/DMA/부분·전체 반환→같은 실행의 비영 기존 중앙 정산/normal claim CAS·멀티노드/진척·ETA/중지/drain을 수용한다.
같은 설치 전체 P2 API/CLI/worker 여정→P3 offline 신규 host/복구·backup/restore/RPO/RTO/운영/RC·최종 회귀가 이어진다.
완료한 설치·키 공급·빈 source 확인을 반복하지 않으며 과거 Unknown 복구를 새 설치의 선행조건으로 되돌리지 않는다. 첫 배포판 미완료·완료일을 확정할 근거는 아직 없다.
