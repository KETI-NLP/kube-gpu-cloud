# v0.726 — 실제 V6 owner-loss·원래 객체 복구와 실행 환경 차이

2026-10-18 KST. 같은 제품 source5bdb283/구현4a64082/schema062·설치724/CPU 제품718을 유지한다. [봉인 원문·실패와 성공](../evidence/installed-v6-owner-loss-acceptance-v0726-2026-10-18.json), [이전 실제 설치/4hook](arm-v6-export-private-acceptance-v0724.md), [명시적 승인 범위](spark-v6-approval-scope.md). **실제 operator 관측 복구 수용이며 첫 배포판·사용자 GPU 정산 완료가 아니다.**

## 실제 일반 Pod 실패와 원인 대조

현재 권한·원래 node UID/boot·설치39모듈 SHA·driver/module/BTF/ops·원래 bpffs·제품718을 다시 검사했다. 첫 readonly preflight는 `_ops` tuple을 정수와 비교해 실패했고, 다음 readonly 시도는 원래 증거 파일명의 O_EXCL 충돌로 실패했다. 제품/host 변경 전이며 두 원문은 보존했다. 검사 형태와 새 증거명만 교정한 preflight-v2는 exit0이다.

기존 승인 envelope의 임시 Pod/deny-all 정책을 생성했다. 실제 원래 actor는4포트(RM/UVM/retirement/imported graph) 후 exporter factory에 들어가기 전에 거절됐다. 실제 parent/child exit1·핀 선언/영수증·자기 import 작업0이다. 실패한 actor는 재시작/재부착하지 않았다.

별도 helper 구성요소 진단은 원래5포트/42hook·miss0으로 시작/정리됐다. 원래 임시 Pod에서 별도 새 actor 진단은 같은4포트 거절을 재현했고 자기153FD EBADF·actor close 성공·thread 종료·cleanup 오류0을 확인했다. helper 구성요소 진단이 기록한 FD는 보이는138개이며 전체170FD의 직접 close 증거로 합산하지 않는다.

주소를 출력하지 않는 읽기 전용 비교 결과는 다음과 같다.

| 현재 환경 | CAP_SYSLOG | kptr_restrict | BTF | module text/symbol·정확한 export ops |
| --- | --- | --- | --- | --- |
| 기존 capability 목록의 임시 관측 Pod | false | 1 | 통과 | 거절 |
| 원래 승인된 기존 toolkit helper | true | 1 | 통과 | 통과 |

이 차이를 감추려고 kptr sysctl·새 capability·privileged Pod·driver/runtime/RBAC/CNI를 추가하지 않았다. 원래 설치의 신원 검사를 제거하지 않았다. **일반 관측 Pod의 V6 기동은 여전히 미수용**이며 기존 helper 결과로 소급하지 않는다. 추가 권한을 부여한 공식 배포라고도 표시하지 않는다.

## 기존 helper에서의 실제 전체 V6

같은 승인 범위와 원래 helper UID/이미지/boot·현재 권한·설치39 SHA·기존 mount를 새로 확인했다. 이미 CAP_SYSLOG를 가진 원래 helper에서 **별도 새 owner**로 설치된 원래 `OriginalTargetTraceActor`/pin port를 사용했다. production overlay/monkeypatch/TEST port·새 source/key/epoch·새 Pod/capability 생성0이다. 실패한 actor의 재시작이 아니다.

원래 V6 **42hook/44map/42program/42link·170trace FD/128pin**의 선언→원래 영수증을 보존했다. V6 observation profile은 `/v6`, pin receipt profile은 원래 계약의 `/v5`다. 핀 선언과 같은 객체 ID/role·map 형태·program tag·link cookie/type·miss0을 검증했다.

owner를 실제 `os._exit(0)`시켜 FD/thread 소유자를 종료하고 원래 pidfd의 종료를 확인했다. 그 뒤 **같은 keyless 원래 receipt를 읽기 전용 restore**해 동일 객체를 재개방했다. 새 hook/맵 생성·재부착·기존 history 재구성은 하지 않았다. 초기 exporter counts0에서 자기 참조의 후속 변화를 관측했다.

자기16KiB NO_MAP sysmem export/import1개만 사용했다. GPU compute/channel/VA/mmap·실제 사용자 학습/추론이 아니다.

| 실제 시점 | exporter-private create/destroy return | pending private 세대 | import–SGT–DMA 해제 연결 |
| --- | --- | --- | --- |
| import·exporter 참조 유지 | 1/0 | 1 | 0 |
| exporter root/FD close·importer 유지 | 1/0 | 1 | 0 |
| 자기 importer/root/FD 전부 close | 1/1 | 0 | 1 |

RM create/destroy는2/2·UVM0·errors0, 최종 같은 exporter-private 세대free-return1과 같은 import/SGT/DMA 연결1을 확인했다. 원래 coverage/current·zero-miss 검사와 두 번 동일 snapshot 계약이 유지됐다. backing/client/device/firmware/전체 inventory 완전성·물리 반환/fence·allocation/회계/execution 권위의 false는 그대로다. balanced counter나 API404/Pod 종료로 물리 반환을 만들지 않았다.

## 명시적 정리·제품 보존

기존 current/원래 receipt 하에서 자기128핀을 **계획된 관측 종료**로 retire했다. 같은 mount/디렉터리 inode를 검증하고 원래128+quarantine128 이름 총256개 부재를 독립 확인했다. 이것을 관측 연속성이나 사용자 S1/물리 반환 증거로 만들지 않는다.

앞서 실패한 임시 관측 Pod와 정책은 원래 UID 조건으로만 정리했다. 첫 cleanup은 API가 기본 false인 `hostNetwork`를 생략했는데 검증 도구가 직접 key를 읽어 **DELETE 전에** 중단됐다. 원래 원문·이미 끝난 retire/256이름 부재 영수증을 보존하고 기본값 비교만 교정한 후속 단계로 DELETE를 각각 단회 수행했다. 핀 retire/DELETE 재발행·Pod 재생성0이다. 최종 두 객체의 부재를 확인했다.

기존 helper/node boot·22설치 prefix/196source·Python/parent inode/SHA·원래 mount를 보존했다. 제품718 원래4Pod/Deployment UID Ready/restart0·설치39모듈 SHA·같은 사용자 TLS API GET·DB/PVC/non-release 불변을 확인했다. 기존 ExecutionUnknown/rev6·예약active·Unknown180µC/Credit held180/차단·source0/report없음/releasefalse가 그대로다. DB35/수동SQL·새 회계기/원장 mutation·Unknown 해제0이다.

## 실제 종료·시험 수와 검토

private roots는 `/tmp/gp725-v6-owner.b2C1w6Jl`(일반 Pod 실패/원인 대조)와 `/tmp/gp726-v6-helper.BOI3u5is`(기존 helper 실제 수용)다. helper preflight78360/actual74024/own-import·actual-pin/최종cleanup25501/current32980·독립 감사는 actual exit0이다. 이전 readonly/일반 Pod actor 실패와 삭제 전 cleanup 중단은 exit1 원문으로 보존하며 후속 성공으로 덮어쓰지 않는다. 하위 terminal 기록 수는 pytest/테스트 수가 아니다. 종료된 handle/O_EXCL writer를 재poll/재실행하지 않는다.

생산/TEST 코드 변경0·새 pytest **수집0/실행0/통과0**이다. 같은 source의 이전681파일 **21512수집/call/종료/통과·실패/오류/skip0**는 [이전 전체 수용](corrected-candidate-full-closure-v0721.md)의 참조이며 이번 실행 수에 합산하지 않는다. source1713/SQL001..062/uv.lock·원본11/동결45·과거 서명/Gap/Unknown을 보존했다. 문서/봉인 원문 검토와 커밋 후 재검토·작업 트리 확인을 수행한다. v724의 짧은 stat28.32% 증가 관측도 보존하며 이번에는 대표 부하/노드 전체 성능/SLA를 측정·수용하지 않았다.

## 미완료 조건·다음 개발과 시험

1. **P1-O3/R2:** 현재 V6의 공식 prospective source/key/epoch custody·raw/S1를 실제 사용자 실행 범위와 연결하고, 독립 전체 inventory/allocation/end/fence/host FD-VMA의 적격성과 현재성을 검증한다. 기존 source196의 과거 누락을 새 V6 payload로 소급 바인딩하지 않는다. 기존 helper의 operator 복구를 일반 관측 Pod·공식 사용자 S1 수용으로 대신하지 않으며 새 권한/sysctl을 몰래 추가하지 않는다.
2. 같은 실제 사용자GPU/LWS의 raw/archive/headACK/replay/current·응답 유실/경쟁/재시작을 기존 중앙 **비영** usage/release/원장/Credit에 연결한다. 지원 범위의 다중노드 학습/추론 결과·진척/ETA·중지/drain·해당 실행 정산을 수용한다. 자기16KiB 진단은 이 항목의 완료 증거가 아니다.
3. 같은 설치의 P2 완전 offline/TLS/분리DB역할/migrate→DB-owner bootstrap→check/API/CLI/worker 사용자 여정·제한 자격 발급/거절/철회·재시작 복구, 고정 범위P3 동시성/장애/upgrade/민감 backup·restore/외부 source 회수/RPO·RTO/runbook/RC와 최종 회귀를 완결한다.

이미 완료한 OS/설치/전수/4hook/owner-loss를 문서만을 위해 반복하거나 선택 기능/지원 범위를 늘리지 않는다. oldGap/Unknown180/697 철회·과거 Finish/Begin/CRI 정확한 원인 미확정·첫 배포판 미완료를 유지한다.
