# v0.678 — 새boot/V3 source binding CAS·세대 회수 수용

기준 `ba9f80f` / schema062. [검증 증거](../evidence/current-boot-v3-source-binding-v0678-2026-10-16.json). 제품 source `8d66ad3` / image675·Spark의 설치된745-payload를 유지했다. 이번 개발 변경은 세 번째 epoch의 실패/경쟁/보존 시험1파일뿐이다. 기존 material/v2·FIRST·중앙 source 등록/멱등성·불변 이력·audit 경로를 재사용하며 새 권위/회계기·SQL은 추가하지 않는다.

## 현재성·승인 범위와 선행 검사

같은 cluster/user-25cp2/system namespace·제품 v0580 namespace UID·4개 제품 Pod UID/Ready/image675·원래 toolkit helper UID/image/container/restart·노드 UID/boot를 현재 검사했다. Spark boot는 `740756ad-e5bb-4547-8f43-85c3dba85604`, 설치 manifest는 `d4f708b71d7cb6c029e06b13068614af0f90bfef12f09be84092ec306edd48c6`다. 기존 ARM prefix18개·source/material168파일·parent inode/owner/mode·설치 import28 SHA·원래 device UUID/minor를 확인했다. device 조회·설치 import 성공을 GPU 무활동/반환 증거로 취급하지 않았다.

직전 source4개는 각각 allocation/launch_fence/independent_deadline/physical_release의 revision2다. 원래 material/key/token/등록 bytes를 열어 같은 TLS origin에서 현재 등록과 중앙 세션0을 확인했다. 유지되는 source ID·principal·device·project와 바뀌는 boot/build/epoch를 명시적으로 구분했다. 새 boot를 과거 source의 연속성으로 승계하지 않는다.

기존 승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform parent 조합을 재사용했다. 임시 installer는 privileged=false/hostNetwork=false/SA token 미탑재/GPU request0·Never 이미지·bounded emptyDir/deadline이며, egress는 같은 API의 현재 Service/Pod IP와8443만 허용했다. 새로운 RBAC/OS/원래 CNI 설정·credential/노드·kubelet·observer를 바꾸지 않았다. 정상 Pod 생성의 네트워크 처리를 별도 CNI 설정 변경과 혼동하지 않는다.

기존 issuer의 로컬 운영자 token은 격리 system namespace Pod의 emptyDir에만 전달했다. 현재 me/tenant/project·API TLS를 확인하고 기존 공개 CA 파일을 SHA 검증해 재사용했다. OIDC issuer/key·native journal key를 회전하거나 관리자 자격을 내구 source custody에 복사하지 않았다. source 자체의 목적별 key/token4개는 기존 공식 material/v2가 새 epoch를 위해 생성했다.

## 같은 ID의 전향적 CAS2→3·빈 FIRST

원래4개 source ID와 principal/capability/device/project를 유지하고 새boot·745-payload/설치 manifest에 대한 공통 authority binding을 선언했다. 같은 ID에 새로운 epoch/key를 prepare한 뒤 공식 register의 기존 관리자 현재 권한 검사·If-Match2·원래 immutable idempotency request로 revision3을 등록했다. 같은 material/요청의 exact replay 응답이 일치했고, 공식 FIRST는 새 epoch의 빈 outbox만 초기화했다. 과거 source/partial root를 채택하거나 과거 원문을 다시 서명하지 않았다.

등록·서명 key·빈 outbox는 allocation/fence/물리 반환·GPU 실행/정산 권한의 실증이 아니다. 중앙 세션·내구 raw·ACK는4개 모두0이고 execution/accounting/release flags는 false다. 실제 GPU workload·daemon·NRI observer·native source 발행/사용량·원장/Credit 정산을 새로 실행하지 않았다. 중앙 등록/멱등응답/audit의 정상 DB 쓰기는 있었으며, 이를 운영DB 접촉0이라고 표시하지 않는다. agent의 수동 SQL/migrate/35DB 접촉은0이다.

원래 작업 journal은 기존 `private_lifecycle_history`의 SQLite intent·hash-chain·불변 trigger를 재사용한다. 새로운 자원/회계 원장이 아니다. 완료된 prepare/register/FIRST의 intent를 다시 생성하지 않았고, 이후 원래 UID 정리와 실제 absence 관측도 같은 hash-chain에 남겼다.

## 실패·계속 지점·정리 후 독립 검증

초기 읽기 전용 catalog 어댑터는 dict를 기대하는 코드에 list를 전달해 원격 catalog 호출 전에 TypeError로 멈췄다. host 검사 결과와 원래 코드/실패 로그를 보존하고 아직 수행되지 않은 GET만 올바른 packet으로 완료했다. 등록·키 생성·Pod 생성 재시도는 없었다.

allocation의 prepare/register/replay/FIRST 완료 뒤 다음 단계의 로컬 기록기 이름 검사가 underscore를 거절했다. child/원격 호출 전에 멈춘 것을 원래 journal과 산출물로 확인했다. 닫힌 ASCII 이름 검사를 보정한 뒤 미호출 release3종만 진행했다. 완료한 allocation 생성/등록/FIRST는 반복하지 않았다. 실패를 숨기거나 원래 intent/원문을 지우지 않았다.

Pod UID `b8206908-9f5b-4ee2-8d3c-add422d1e668`를 현재 권한·알려진 UID 조건으로 먼저 정리하고 부재를 관찰한 다음, 원래 UID의 임시 정책만 정리했다. source/material28파일·이전168파일·공개 CA·설치물은 보존했다. 정리 후 원래 RO helper에서4개 current revision3·빈 outbox/중앙 세션0·새28파일 SHA·이전168파일 SHA·원래 parent pin을 독립 재검증했다. 직전 epoch2의 token4개는 실제 GET에서 모두401이었고, 원래 파일은 그대로였다. 단계 전후 등록/빈 source의 성공을 실제 native 권위로 승격하지 않았다.

같은 제품 API의 사용자 TLS GET에서 원래 ExecutionUnknown/rev6·예약 active·Unknown180µC·Credit held180/차단·meter source0/report 없음/release false를 확인했다. 제품4 Ready/restart0·DB/PVC UID·non-release Secret·node/helper 신원은 유지됐다. API 객체 부재는 물리 반환이 아니며 oldGap/Unknown의 소급 해제·새 project 예산 우회도 없다.

## LOCAL 시험과 남은 적격 반환 경로

신규4개는 allocation와 release3종 각각에서 **1→2→3의 원래 material 보존**, 새boot/build binding, 세 번째 등록 응답 유실 뒤 동일 request replay, 이전 token401·경쟁 stale CAS 거절·불변 등록 이력[1,2,3] 및 session/usage/ledger/reservation0을 새 `/tmp` PostgreSQL에서 검증한다. 이것은 실제 클러스터 GPU/fence 증거가 아니다. actual 등록·current/401과 LOCAL SQL 이력 검증을 구분한다.

최종 관련7파일은 **440 수집/440 실행/440 통과·신규4**, 경고2·실패/오류/skip0·collection/JUnit exact·JUnit298.319초다. 기존 partial/재시작/creator 경쟁·권한 회수·stale/revoked CAS·FIRST/기존 source 경로 회귀를 포함한다. 집중4 통과는 최종440에 합산하지 않는다. source1676의 시험 전후 SHA 일치·변경 시험1/기존1675 불변·전체 프로젝트 수집/실행0이다. SQL001..062/uv.lock/원본11/동결45/서명/native/기존 dump·oldGap/Unknown을 보존했다.

현재 [release source 설치자](../../packages/agent/src/gpu_platform_agent/runtime_gpu_release_sources.py)는 RM USER-only driver를 거절하며, [driver quiescent](../../packages/agent/src/gpu_platform_agent/runtime_gpu_driver.py)도 이를 완전 반환 증거로 허용하지 않는다. 이 거절은 유지했다. V3 import·새 등록·typed component의 counter 균형만으로 해당 경계를 넘어 실제 사용자 GPU를 시작하지 않았다. 이번에 NVML ALL을 새로 성공 검증한 것도 아니다.

다음 **P1-O3/R2**는 지원 target의 shared/import/export/preexisting/pool/deferred/DMA 완전성을 원래 end/fence/완전 host FD-VMA와 묶어 적격 반환 producer를 통합·검증하는 것이다. RM 부분 목록의 합치기/승격·부분 ALL fallback이나 host-heap-zero 새 gate를 만들지 않는다. 이어 같은 사용자 GPU/S1/current/raw/archive/headACK→기존 중앙 비영 정산·지원 다중노드 학습/추론·진척/ETA·중지/drain→같은P2 여정/복구→P3 장애·복구/runbook/RC·고정 source 전수를 수행한다. 구현 필요 없는 capsule/binding 갱신을 반복하지 않는다. 첫 팀 배포판은 미완료다.
