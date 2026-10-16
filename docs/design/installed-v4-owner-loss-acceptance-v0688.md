# v0.688 — 공식 V4 원래 pin·owner 상실 복구 수용

기준 `afdbc12` / schema062. 실제 제품은 source `f42659a` / image684이며 개발688은 실제 검증·문서만 추가한다. [검증 증거](../evidence/installed-v4-owner-loss-acceptance-v0688-2026-10-17.json). 첫 팀 배포판은 미완료다.

## 계약·환경·영향

v684의 callback 보정을 포함해 v687에서 공식 설치한 ARM prefix의 manifest/payload750·핵심 import33 SHA를 재검사했다. 개인 module overlay·구 prefix 덮어쓰기·재설치 없이 설치된 V4 actor/pin/RO reader를 사용했다. 같은 cluster/user-25cp2/system namespace·Spark UID/boot·기존 helper cgroup inode·고정 nvidia.ko SHA/build-id·kernel7.0.0-1019-nvidia/driver580.178.04·공개 typed symbol8개·원래 bpffs mount receipt를 대조했다.

기존 승인 범위인 hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW exact platform parent를 사용했다. 임시 Pod는 privileged=false/hostNetwork=false/SA token 미탑재·고정 helper image Never·restart Never·deadline1800초·CPU1/memory256Mi·전용 deny-all 정책이다. 실제 영향은 원래34 hook/102 pin/136 trace FD와 자기16KiB NO_MAP/DMA-BUF import 참조다. 별도 work trace FD·GPU 계산·새 mount/RBAC/OS/driver/firmware/source/key/epoch·사용자 LWS grant 변경0이다. hook의 관측 범위는 원래 helper cgroup이며 실제 사용자 S1 범위와 동일시하지 않는다.

## 실제 단일 실행·소유 프로세스 상실·복구

효과 전 current 권한과 원래 target를 확인하고 선언→원래 known receipt 저장→owner 종료를 순서대로 진행했다. 실제 owner는 actor.close가 아니라 `os._exit(0)`으로 FD/thread 소유권을 잃었다. pidfd의 양성 종료/exit0을 확인한 살아 있는 부모가 같은102 pin 영수증으로 읽기 전용 복구했다. 새 observer 부착·다른 token 재채택·과거 Gap 소급0이다. 부모·remote·owner·work 코드의 문법과 실제 설치 module SHA도 실행 전에 검사했다.

그 뒤 한 번의 자기16KiB exporter/importer 작업을 시작했다. 같은 원래 pin에서 세 단계의 일관된 이력을 읽었다.

| 원래 관측 | 두 참조 유지 | exporter root/FD 종료, importer 유지 | 마지막 자기 참조 종료 |
| --- | ---: | ---: | ---: |
| system page 미종료 | 1 | 1 | 0 |
| DMA 미종료 | 2 | 2 | 0 |
| DMA-BUF import 미종료 | 1 | 1 | 0 |
| OS 생성/양성 종료 | 132/73 | 139/98 | 154/154 |
| RW 생성/양성 종료 | 2/0 | 2/1 | 2/2 |

최종 page free1/DMA unmap2/import release1·동일 세대 page↔DMA 양성 쌍1·OS 이전 세대84를 보존했으며 세 단계의 오류0이었다. contiguous page는 이번 작업에서 생성0이므로 그 양성 경로를 새로 검증했다고 주장하지 않는다. 단순 close/프로세스 종료나 counter 균형만을 반환 증거로 쓰지 않는다.

중요한 미완료 증거는 `unresolved_or_preexisting_DMA_inputs=1`이 세 단계 모두 유지된 점이다. 현재 graph는 그 DMA를 나중에 보인 주소/양성 종료만으로 page와 연결하지 않는다. importer가 원인이라고 단정하지 않으며 원래 import/backing 출처·외부 peer/preexisting/pool/deferred 완전성은 다음 구현 대상이다. 최종 오류0·균형 결과도 전체 GPU 반환/fence/정산 권위가 아니다.

## 명시적 종료·정리·현재 제품 보존

원래 영수증과 current 권한으로 planned observation stop을 명시해102 pin을 retire하고 candidate FD를 닫았다. stop 결과의 continuity/execution/allocation/whole-target/physical-release/accounting/settlement는 모두 false다. 원래 RO helper가 같은 mount에서 자기102개 원래 이름과102개 quarantine 이름의 부재를 독립 확인한 뒤에만 원래 Pod UID `025698f0-18cf-4475-99ae-ab616ec95c1f`와 정책 UID precondition으로 정리했다. 부재는 관측물 정리 증거이며 GPU 반환 증거가 아니다. 원래 exec·work terminal은 각각0이며 재실행0이다.

기존 capsule20/source-material196 SHA·parent/Python pin·원래 mount·빈 stage·route leaf 부재를 보존했다. 원문과 설치물은 삭제하지 않았다. 정리 후 같은 제품 API의 사용자 TLS GET과 핵심 import33 SHA·Ready4/restart0·기존 DB/PVC/non-release Secret UID를 다시 확인했다. ExecutionUnknown/rev6·예약 active·Unknown180µC·Credit held180/차단·source0/report 없음/release false는 유지한다. 정상 API 조회 외 수동 SQL/migrate·보존35DB 접촉0이다.

## 관련 시험·미완료·다음 티켓

제품 코드가 바뀌지 않은 상태에서 actor/pin 실패·응답 유실/부분 pin·RO reader·typed history/renderer·capture/import 회귀7파일을 실행했다. **118 수집/118 실행/118 통과·신규0**, 경고2·실패/오류/skip0·collection/JUnit exact·73.38초다. source1689 전후 SHA가 같으며 이전631/322 통과는 합산하지 않았다. 전체 프로젝트 수집/실행0이다. 설계/원본 hash·OpenAPI·CRI proto·Ruff lint/format·diff 공백·보호 경로 불변 검사7개도 통과했다. SQL001..062/uv.lock/원본11/동결45·원래 signed raw/native/dump·oldGap/Unknown·기존 RM USER-only release 거절을 보존한다.

다음 **P1-O3/R2:** 남은 DMA 입력1의 원래 import/backing 출처와 exporter-peer/preexisting/pool/deferred 범위를 규명해 세대·실패/경쟁/재시작 시험으로 보강한다. 같은 current/end/fence/전체 host FD-VMA와 적격화한 뒤 실제 user GPU/raw/archive/headACK→기존 중앙 비영 usage/원장/Credit 정산·지원 다중노드/진척·ETA/중지·drain→같은 P2 공식 사용자 여정/복구→P3 장애/backup·restore/RPO·RTO/runbook/RC·고정 source 전수로 이어간다. 완료한 OS/설치/단순 owner 상실 반복·새 회계기·oldGap/Unknown 소급 해제0이다.
