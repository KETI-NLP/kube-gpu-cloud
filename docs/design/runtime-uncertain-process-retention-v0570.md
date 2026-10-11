# 불확실 drain의 원본 프로세스 수명 보존 — v0.570

기준 `652a9cc` / schema062. [직전 실제 예약 전 준비](runtime-native-pre-reservation-custody-v0569.md), [현재 상태](status.md), [검증](../evidence/runtime-uncertain-process-retention-v0570-2026-10-12.json). P1-O3 실제 whole 기동 전에 발견한 수명 결함을 보정한다. 이번은 코드 및 실제 **로컬 프로세스/FD** 증거이고, 실제 pilot GPU·native allocation/fence·적격 반환·비영 정산 수용은 아니다.

## 결함과 같은 원본 보유 계약

기존 최초 whole 명령과 Owned frontend는 drain 실패 시 `_uncertain_originals`에 runtime/owner/thread/custody 및 `stack.pop_all()`을 보존했다. 그러나 이어 오류를 반환하거나 예외를 전파하면 공식 CLI·manager의 원래 제품 자식은 `SystemExit`로 끝난다. 전역 목록은 프로세스 밖으로 보존되지 않으며 FD copies가 살아 있다는 주장은 성립하지 않는다. 부모의 listener/kubelet/primary copies가 존재해도 자식의 원래 S1/manager/native service 수명 전체를 대신하지 않는다.

기존 [최초 명령](../../packages/agent/src/gpu_platform_agent/runtime_kubelet_command.py)과 [Owned 명령](../../packages/agent/src/gpu_platform_agent/runtime_host_owned_command.py)의 **불확실한 drain 분기만** 바꿨다. 같은 original tuple/ExitStack을 전역 목록과 현재 호출 frame에 유지하고 오류 반환을 하지 않는다. 최초 drain에서도 interrupt/SystemExit가 원래 stack을 닫는 경로로 빠지지 않도록 BaseException을 보유한다. 정상 성공·확인된 정상 drain·기동 전 입력/권한 거절의 종료 규약은 유지한다.

이 보유는 deny-only다. SIGINT/SIGTERM은 보유한 원본을 버리거나 새 기동·retry·native stop/kill·회계 해제를 하지 않는다. 진단 sink가 없어도 종료하지 않는다. 고정된 `RuntimeOriginalKubeletUncertainRetained` 외에 exception text/locals/credential을 출력하지 않는다. 전역 진단 목록이 소실돼도 현재 frame의 strong reference는 그대로 남는다. timeout·신호·관측 누락을 완료로 해석하지 않고, 기다림이 깨어나도 반환하지 않는다.

새 CLI/config flag·source/profile·권위 journal·일반 runner·회계기·복구 owner·자동 재시작을 추가하지 않는다. 단기 자격 만료/권한 철회가 새로운 실행을 허용하지 않으며, 보유 자체는 권한 lease나 allocation/fence/physical-release 증거가 아니다. 기존 current/CAS/멱등성/불변 이력·중앙 usage/release·원장·Credit·원자 회계/감사는 변경하지 않았다.

## 운영 영향과 아직 증명하지 않은 것

불확실한 drain에서 CLI/제품 자식은 오류 반환 대신 같은 프로세스로 남는다. 기존 부모 manager의 raw pidfd 관측·한 번의 SIGTERM·live close 거절을 유지한다. 이를 terminal 실패로 표시하거나 같은 source/S1에 새 producer를 띄우지 않는다. 같은 live 원본을 관측하고 private 입력/Pod/FD를 보존해야 한다. 보유된 process를 임의 종료하거나 Pod를 timeout 정리하고 Unknown 예약/Credit/slot을 해제하는 절차는 없다.

이 수정은 **보유**만 다룬다. SignedOwned 복구·독립 적격 반환·중앙 정산과 원본 보유 수명의 실제 운영 연결은 별도 수용이 필요하다. 새 owner 인수나 검증 없는 release trigger를 제공하지 않는다. SIGKILL/host loss/운영 환경의 강제 종료를 막거나 그 뒤 원본 FD를 복구한다고 주장하지 않는다. 그 경우 기존 불확실 이력과 독립 조사/복구 경계를 유지한다. 재기동이나 빈 cgroup/Pod 부재는 물리 반환 증거가 아니다.

## 로컬 시험과 기존 회귀

[신규19](../../tests/test_runtime_uncertain_process_retention.py)는 깨끗한 isolated interpreter에서 실제 제품 명령의 drain 분기를 실행한다. 최초 경로의 frontend stop/close·execution close·runtime stop/close·interrupt/SystemExit와 Owned stop/close 실패, 전역 목록 소실 및 stderr sink 유실을 포함한다. private input을 same original FD로 보유한 채 original Popen/pidfd·kernel incarnation·inode를 확인하고 SIGTERM/SIGINT/SIGTERM 후에도 live/FD 유지·원래 stack callback 미실행을 대조한다. 부모의 borrowed FD도 유지한다.

native runtime/frontend/recovery/permission 양성은 명시적인 TEST port다. 실제 rootful/native backend·GPU·allocation/fence·정산은 시험하지 않는다. SIGKILL은 확인된 **자기 disposable 로컬 fixture 자식**의 terminal 정리에만 사용하며 pilot/native GPU 정리로 해석하지 않는다. 기존 lifecycle unit 시험의 TEST retention-exit injection은 disposable port teardown에만 사용한다. 제품 경로는 이 TEST escape를 제공하지 않는다.

관련9파일의 고유 case/JUnit·동일 source·실제 실행/통과 수와 정적 검토는 연결된 최종 증거가 기준이다. 첫 집중31과 수정 중 예비 관련 실행·16,517 수집은 최신 결과에 합산하지 않는다. 확정 source 전체576파일 16,522는 **수집만**이고 전수 실행0이다. 로컬 fixture는 새 /tmp만 사용하고 보존35DB를 시작하거나 migrate하지 않는다.

## 실제 현재 상태·보존·다음 작업

이번 실제 pilot 작업은 같은 승인 대상의 GET/공식 API·CLI TLS와 native DB TLS READ ONLY다. 같은 제품4/Secret/API·DB Pod/node/helper·Ready scope3/placement2/Draft1/policy2/Credit 및 중앙 group/예약/hold/authority/usage/ledger0을 전후 대조했다. host/Pod/RBAC/Secret/native/S1/route/signal/GPU·source CAS/FIRST/rawACK 쓰기0이다. 제품 image523·host source566/payload706은 보정570과 다르며 보정 코드를 아직 설치하지 않았다. source current 새 수용을 주장하지 않는다.

source1527 중 기존 제품2·TEST2 변경과 TEST1 추가뿐이다. 다른 기존1522/native70·SQL001..062/uv.lock63·원본11/frozen45·서명 이력·직전38증거/private5896을 보존한다. 새로운 PG fixture만 허용하며 기존 DB·Unknown/Credit/slot의 임의 SQL/timeout 해제는 없다.

다음 P1-O3는 v568/v570 보정을 **한 coherent offline 공급물**로 연결하고, 옛 prefix/원문/키/source ID와 불변 이력을 유지한다. 같은 current scope/placement·예약 전 준비에서 공식 actual group/Pod와 original manager/primary/fresh kubelet의 전 수명, checked 전환/실패 원복, first whole/SELF/GPU를 연결한다. group의 start-before30초·지원60초/scope 만료를 임의 늘리지 않으며, 완료한 준비/metadata 기동/공급을 변경 없이 반복하지 않는다.

이어서 독립 allocation/fence/raw/headACK/current·적격 반환·기존 비영 usage/release·원장/Credit 정산·다중 노드 → 같은 설치 P2 공식 사용자/복구 → P3 운영/runbook·RC/최종 전수다. 같은 승인 재질의·선택 UI/부가 기능 확대 없이 진행한다. **첫 팀 사용 배포판은 미완료**다.
