# v0.618 — 종료된 원래 수명의 Unknown: 기존 복구 적용성 감사

기준 `8fe2268` / schema062. 제품 source `b401f05`/image616은 그대로다. [증거](../evidence/terminal-unknown-recovery-applicability-v0618-2026-10-12.json). 이번은 실제 읽기 전용 감사·기존 시험·문서 증분이며 새 구현 성공으로 표시하지 않는다.

## 확인 결과

현재 사용자 API TLS GET에서 Ready4·설치 모듈 SHA·ExecutionUnknown6/예약 active·ApiAbsent UID known·Unknown180/Credit exposure blocked·계량/release 없음 유지다. 같은 handle74303에서 원래 native2 terminal137을 재확인했다. 부모·native를 닫거나 재기동·FD 재채택하지 않았다.

양 노드의 current UID/boot/helper/exec 권한을 대조하고 기존 read-only host helper로 원래 native-root의 동일 directory pin/빈 상태와 지정 original S1 host journal 부재를 재확인했다. 호스트 원문·key·journal 생성/수리, GPU/DB/권한/설치 mutation0이다. 경로 부재와 종료는 NeverAllocated·물리 반환·fence 권위가 아니다. 외부 archive에 별도 원본이 보관됐는지는 확인하지 못했다.

| 기존 복구 | 필수 입력과 이번 적용성 |
| --- | --- |
| allocation raw copy | 원래 signed bootstrap/journal의 committed Close 필요. 현재 지정 journal 없음. |
| GPU root cleanup | S1 closed inventory·Known parent·원래 pin/Program/Ready 필요. 이번 S1 journal 없음. 정리 결과도 GPU 반환 권위가 아님. |
| CPU Owned cleanup | 원래 S1 reference·signed CPU bootstrap 필요. GPU 반환/회계를 승인하지 않음. |
| joint CRI recovery | 같은 live retained kernel FD와 joint Owned graph 필요. 종료한 native의 FD를 PID/파일로 재채택할 수 없음. |
| LWS object UID recovery | Unknown Create/UID null의 logical cleanup 전용. 이번은 UID known/ApiAbsent라 적용 대상이 아니며 Credit 해제도 하지 않음. |

관련 코드: `runtime_allocation_recovery`, `runtime_gpu_root_recovery`, `runtime_sandbox_host_recovery`, `runtime_kubelet_recovery`, `UserServingRecoveryService`. 기존 경로의 생성/정리 조건 분리를 읽었지만 누락 원본을 만들어 채우는 허용은 없다. fixture 양성을 실제 권위로 확대하지 않는다. 지금 현재 software 수정만으로 이 자료 부재를 적격 반환 증거로 바꿀 수 있다고 주장하지 않는다.

## 시험·보존

현재 고정 source1584의 missing-Close/Unknown root/legacy S1/FD loss/missing member raw 거절 시험5 nodeid, **10 수집/실행/통과**·fail/error/skip0·경고2·literal collection/JUnit exact·소스 전후 동일·새 /tmp PG 정리다. 초기 보호 recorder umask077로 합성 rootfs mode가 선언값과 달라4 통과/6 setup error였다. 검증된 runner의0700 outer root/정상 fixture umask022로 재실행했으며 제품 경계는 변경하지 않았다. 두 실행을 합산하지 않는다. 이번 전수 수집/실행0·35DB 접촉0·SQL/lock/원본11/frozen45/native70/서명·과거86증거 보존이다.

## 재개 조건과 남은 목표

이 Unknown은 공유 tenant 예산을 차단하며 기존 적격 복구 입력이 없다. **원래 signed 복구 자료의 실제 보관 경로/입력** 또는 **공유 위험 격리 근거를 갖춘 독립 검증 환경으로의 수용 대상 변경 검토**가 필요하다. 이는 RBAC 추가 승인 문제가 아니며 누락 history를 새 source/서명으로 소급하거나 Unknown을 SQL/timeout으로 해제·새 project/tenant로 우회하지 않는다. 새 환경이 필요하다면 대상·DB/예산·자격·노드/GPU·외부 source·host 영향과 기존 승인 차이를 먼저 명시해야 한다. 명칭만 새 namespace/tenant인 같은 공유 위험 환경은 대안이 아니다. 기존 pilot/Unknown/원문은 보존한다.

목표 범위를 축소하거나 완료를 선언하지 않는다. 재개 후 실제 동일 실행의 NRI/raw/headACK/current·다중 노드 GPU·독립 반환·기존 중앙 비영 정산, 그 동일 설치의 P2 사용자 여정 및 P3 장애/복구/RC·전체 회귀를 계속해야 한다. 완료한 이미지 공급/RBAC/로컬 registry·bootstrap·인증 구현을 반복해 진척으로 표시하지 않는다.
