# 미확정 route 보존과 kubelet 종속 제어 통신

2026-11-08 · 중앙/gateway `3e2de0ec` · 노드 `a9bb9961`/03531b09·986파일 · schema068.
[상태](status.md) · [남은 필수 작업](../handoff/sol-development/04-remaining-work.md) ·
[검증](../evidence/route-interruption-control-2026-11-08.json).
첫 배포판은 미완료다. 이번 작업은 기존 cafe3acd/c9fd7a63의 부분 복구이며 정상 사용자 GPU·비영 정산 수용이 아니다.

## 구현한 제한된 복구

`runtime_route_interruption.retain`은 원래 route와 target 디렉터리를 기존 순서로 잠그고,
plan/transition digest·boot·defaults/디렉터리 pin·원래 body inode/원문을 재검사한다.
발행 intent가 남고 완료/신호 기록이 없는 경로에서 활성 leaf를 만들거나 지우지 않는다.
자기 디렉터리 안에 원래 body와 같은 inode인 `retained` 링크 및 불변 intent/receipt 두 개만 추가한다.
발행 결과는 계속 unknown이다. link 전 fsync·배타 생성·같은 inode 재개·다른 inode/leaf 보존을 유지하며
기존 `route.retire`가 이 보존 파일을 검증하도록 연결한다. 기존 plan/transition/발행 이력은 고치지 않는다.

`RejectedActivationCleanup`은 같은 caller PID/thread·원래 Popen/pipe/FD/callback 및 정책에만 결합한다.
원래 port의 `transport_rejected=True`, `pending=activate`와 효과 집합은 그대로 둔다.
복구 view는 한 번만 claim하고 restore→restore-ready→close만 보낼 수 있다.
다른/늦은/부분/잘못된 응답은 버리거나 재동기화하지 않고 다시 거절한다. timeout은 같은 pending만 관측한다.
restore/종료를 재전송하거나 port/driver 완료 flag를 꾸미지 않는다.
성공 종료에도 부분 activation 사실은 `no_runtime_attempt=False`여야 하며 pre-native v1로 정규화하지 않는다.

`RestorationWitness`는 신호 전에 명시된 현재 kubelet의 별도 읽기 전용 pidfd를 잡는다.
원래 signal intent의 전체 신원과 같은 kernel fd pin이 맞을 때만 기존 transition 엔진으로 종료를 관측한다.
신호·프로세스 검색/adoption·GPU 호출 권한은 없다. 이 검사는 kubelet metadata이며 GPU 반환/회계 권한이 아니다.

## 실제 적용과 연결 유실

같은 Spark holder `b6987eff-2d20-4e3c-a523-369fb18de519`, 같은 boot와 원래 actor/kubelet,
기존 bootstrap subject/access·Ready/configz·기본 endpoint를 먼저 확인했다.
원래 body inode를 보존했고 원래 네 파일의 SHA는 모두 같았다. 이 단계의 활성 leaf/신호/GPU/DB 변경은0이다.
검증한 새 복구 모듈은 별도 helper의 메모리에서만 실행했다. 원래 frame에 코드를 주입하거나 노드986 설치를 덮어쓰지 않았다.

같은 원래 controller가 기존 restore를 한 번 요청했다. 기존 엔진이 route retirement와
정확한 kubelet 한 개에 대한 pidfd SIGTERM intent/returned를 기록했다.
그 뒤 원래 Spark `kubectl exec`와 별도 witness의 통신이 EOF로 끝났다. 두 로컬 transport의 exit0도
원격 original terminal/namespace·자격 정리나 kernel exit receipt가 아니다.
restore pending/거절을 유지했고 신호·restore·activation을 재전송하지 않았다.

별도 읽기에서 같은 boot의 새 호환 kubelet과 현재 bootstrap/Ready·기본 endpoint·defaults를 긍정적으로 확인했다.
원래 네 파일과 retained inode는 보존됐고 `retired.json` 및 restore intent/returned가 있다.
`restore-signal-exited.json`은 없고 원래 actor의 현재 신원 검사도 통과하지 못했다.
해당 `/proc` 경로 부재를 original 종료·fence 또는 GPU 반환 증거로 바꾸지 않는다.
따라서 Spark의 원래 terminal/원복 완료 custody는 **미확인**이다.

workstation1은 아직 activation/start하지 않은 같은 원래 pipe로 한 번 close하고 실제 terminal/exit0·
FD/namespace/자격 정리를 확인했다. 이것을 Spark의 증거로 대신하지 않았다.
원래 S1 각12,288/합계24,576바이트·SHA/head·빈 native intent, source119와 이전 봉인 이력을 읽기 전용으로 대조했다.
중앙35테이블은 사고 접수 뒤와 같으며 이번 사고는 AwaitingFencing·영구 attempt retirement/현재 node 격리·
GPU예약2/Credit1,020μC Unknown 보류 상태다. 사고 종결/원자 해제·정상 GPU/비영 정산은0이다.

## 반복을 막는 사전 거절

재시작할 kubelet을 경유하는 `kubectl exec`를 원래 installer 제어 통신으로 사용한 것이 구조적 결함이다.
더 높은 Kubernetes 권한이나 GPU 드라이버 변경으로 해결할 문제로 취급하지 않는다.
port는 생성 argv도 불변 정책에 pin하고, 알려진 `kubectl`/`oc exec`를 activation 전에 거절한다.
paired driver는 observer/private bootstrap 전 preflight와 중앙 reservation 전에 같은 음성 검사를 수행한다.
기존 최소 cleanup/restore는 이 거절의 대상이 아니다. cleanup이 가능하다는 것이 그 통신의 생존 보장은 아니다.
다른 argv가 이 검사를 통과해도 재시작 독립성·현재 권한·실행 또는 물리 권한을 증명한 것은 아니다.

## 바로 다음 필수 구현·시험

1. 같은 c9fd7a63의 **terminal 유실**을 정직하게 표현하는 제한된 공식 복구 계약을 구현한다.
   원래 S1/current launch 차단·긍정적 kernel/cgroup 종료/범위 확인·불변 봉인·기존 source 재수용을 연결한다.
   기존 pre-native terminal을 꾸미거나 새 owner를 재구성하지 않는다. 기존 중앙 사고/결정/원자 회계 경로만 재사용한다.
2. kubelet 재시작과 독립된 installer 제어 통신 및 같은 원래 remote owner의 생존·응답 보존을 구현한다.
   backend를 argv/설정 bool만으로 수용하지 않는다. 연결 유실/부분 송신/재시작/중복 명령/권한 철회·
   같은 객체/현재성 검증 후 CPU/로컬 시험→실제 **GPU 없는** 최소 재시작 수명으로 먼저 수용한다.
   기존 승인 영향과 대조하고 새 listener/host unit/수명·자격 영향이 생기면 구체적으로 기록한다.
3. 사고 종결과 독립 제어 통신 수용 후에만 새 same-mount frame으로 정상 GPU·비영 정산 P1-O2/O3를 수행한다.
   이어 지원 P1→같은 설치 P2→비영 복원/RPO·RTO/고정RC·전체 회귀 P3다. 목표/종료 조건은 축소하지 않는다.

시험 수와 audit는 연결된 검증 자료를 따른다. 이전536/449/451 또는 초기 setup 오류를 최종 수에 합산하지 않는다.
로컬 CPU pipe/파일/pidfd의 성공을 이번 실제 Spark terminal·물리 fence·사고 종결로 표시하지 않는다.
