# v0.694 — 공식 V5 원래 pin·owner 상실·SGT/DMA 관측

기준 `12e3653` / DB schema062. 실제 제품은 source `75d4796` / image690이며 제품/설치자/시험 코드는 변경하지 않았다. [실제·LOCAL 증거](../evidence/installed-v5-owner-loss-acceptance-v0694-2026-10-17.json). 첫 팀 배포판은 미완료다.

## 환경·계약·허용 영향

같은 cluster/user-25cp2/system namespace·Spark UID/boot·원래 helper cgroup inode·정확한 nvidia.ko/build-id·kernel7.0.0-1019-nvidia/driver580.178.04·공개 typed symbol10개·원래 bpffs 영수증을 대조했다. v693의 공식 V5 설치 manifest/payload754/import37과 기존21개 capsule/196개 source SHA를 전후 확인했다. 재설치·개인 module overlay·소급 source 등록0이다.

기존 승인된 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO root·RW exact platform parent를 사용했다. 임시 Pod는 privileged=false/hostNetwork=false/SA token 미탑재·고정 helper image Never·restart Never/deadline1800초·CPU1/memory256Mi·deny-all 정책이다. V4 대비 hook4/map5/pin13/FD17 증가인 V5 hook38/map39/pin115/trace FD153과 자기16KiB NO_MAP/DMA-BUF import 참조만 사용했다. 별도 work trace FD·GPU 계산·새 mount/RBAC/OS/driver/firmware/source/key/epoch·사용자 LWS grant 변경0이다. helper cgroup을 실제 사용자 S1 범위와 동일시하지 않는다.

최초 읽기 전용 preflight의 로컬 어댑터가 기존 설치 목록 변수로 current 자료를 덮어써 KeyError/exit1이었다. 원래 scope/오류를 보존하고 private 변수 이름만 분리했다. hook/pin/GPU 효과 전 오류이며 제품·시험 코드는 바꾸지 않았다. 보정한 동일 범위 preflight는 통과했다.

## 실제 원래 owner 상실과 관측

효과 전 현재 권한/대상·부모/remote/owner/work 문법·실제 설치 SHA를 확인했다. 선언→원래 known115 영수증 보관→owner `os._exit(0)` 순서로 실행했고 pidfd의 양성 종료/exit0 후 살아 있는 부모가 같은 영수증을 읽기 전용 복구했다. actor.close를 owner 상실로 대체하거나 새 observer를 부착하지 않았다.

그 뒤 자기16KiB exporter/importer 작업 한 번의 세 단계를 같은 원래 pin에서 읽었다. entry 당시 원래 import/SGT/DMA 세대만 연결하며 늦은 주소 연결이나 과거 V4 원문의 소급 해석은 하지 않는다.

| 원래 관측 | 두 참조 유지 | exporter 종료·importer 유지 | 마지막 자기 참조 종료 |
| --- | ---: | ---: | ---: |
| system page 미종료 | 1 | 1 | 0 |
| contiguous page 미종료 | 0 | 0 | 0 |
| DMA 미종료 | 2 | 2 | 0 |
| DMA-BUF import 미종료 | 1 | 1 | 0 |
| SGT 미종료 | 1 | 1 | 0 |
| 원래 import→SGT 연결 | 1 | 1 | 1 |
| 원래 SGT→DMA 연결 | 1 | 1 | 1 |
| 양성 완결 import→SGT→DMA 사슬 | 0 | 0 | 1 |
| 미연결/선재 DMA 입력 | 0 | 0 | 0 |
| 미연결 SGT 입력 | 0 | 0 | 0 |

표는 이번 원래 실행의 관측이다. 이전 V4의 미연결 입력을 동일 객체로 소급 식별하지 않는다. contiguous page는 이번 생성0이므로 그 양성 종료 경로를 새로 검증했다고 주장하지 않는다. 추적한 metadata가 끝나거나 counter가 균형이어도 exporter-peer/preexisting/pool/deferred/firmware·전체 GPU 자원/driver·end/fence/전체 host FD-VMA 완전성은 입증하지 않는다. 기존 physical producer의 ALL-driver/current/end/fence 검사와 RM USER-only 거절은 유지한다. 실제 사용자 signed S1·물리 반환·중앙 비영 정산은 미수용이다.

## 명시적 종료·정리·현재 제품 보존

원래 영수증/current 권한으로 planned observation stop을 명시해115 pin을 retire하고 candidate FD를 닫았다. continuity/execution/allocation/whole-target/physical/accounting/settlement는 모두 false다. 원래 RO helper가 같은 mount에서 자기115개 원래 이름과115개 quarantine 이름의 부재를 확인한 뒤에만 원래 Pod/정책 UID precondition으로 정리하고 후속 부재를 확인했다. 이는 관측물 정리이지 GPU 반환 증거가 아니다. 원래 exec/work terminal은 각각0·재실행0이다.

기존 capsule21/source196·parent/Python pin·원래 mount/빈 stage·route leaf 부재와 원문을 보존했다. 같은 제품 API의 원래 사용자 TLS GET/import37 SHA·Ready4/restart0·DB/PVC/non-release Secret UID를 다시 확인했다. ExecutionUnknown/rev6·예약 active·Unknown180µC/Credit held180/차단·source0/report 없음/release false 유지다. 수동 SQL/migrate·보존35DB 접촉0이다.

## 시험·미완료·다음 개발

관련11파일 **430 수집/430 실행/430 통과·신규0**·경고2·실패/오류/skip0·collection/JUnit exact다. actor/pin 응답 유실·부분 pin·원래 owner 상실/RO 재시작·권한/세대/이력 경쟁·import/SGT/DMA 연결·기존 V4와 import 회귀를 검증했다. source1697 전후 SHA가 같고 이전1925/619/350 통과를 새 수에 합산하지 않는다. 전체 프로젝트 수집/실행0이며 최종 RC 고정 후 전수는 남아 있다. SQL001..062/uv.lock/원본11/동결45·signed raw/native/dump·oldGap/Unknown을 보존한다.

다음 **P1-O3/R2:** 지원 driver의 전체 inventory와 독립 end/fence/전체 host FD-VMA 실행 가능성을 검증하고, 이번 V5 사슬을 포함한 exporter-peer/preexisting/pool/deferred/firmware 범위를 기존 physical fact issuer에 적격화한다. ALL-driver 미지원·RM USER-only 거절을 부분 typed metadata로 우회하지 않는다. 같은 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit·지원 다중노드/진척·ETA/중지·drain→같은P2 공식 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.
