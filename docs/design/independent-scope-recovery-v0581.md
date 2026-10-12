# 같은 설치의 실제 scope 복구·제한 자격 — v0.581

기준 `7de8f83` / schema062. [독립 설치580](create-only-independent-install-v0580.md)의 product/imagev0.579/source03df041를 그대로 사용했다. [검증](../evidence/independent-scope-recovery-v0581-2026-10-12.json)은 실제 scope/RBAC·native 자격과 로컬 시험/공급물 준비를 구분한다. 실제 GPU/첫 배포판 미완료다.

## 현재 실제 scope와 Unknown의 정상 복구

같은 product namespace v0580·API/DB/Secret·node UID/boot/helper·현재 cluster-owner subject를 확인했다. actual installed gpuctl/TLS로 일반 사용자 plan403·관리자 plan/replay·stale revision412를 수용했다. 새 scope `b64558a2-0b06-48d0-9136-7c24c40ddbaf`는 v2 aggregate4CPU/8Gi/2GPU/2Gi scratch·Pod8/group1·bounded defaults·12h·node2·외부 Secret/PVC0이다. 운영자/사용자 자격은 같은 시험 issuer/key/kid/subject를 새 private1h 토큰으로 갱신했다. 제공자를 선택하지 않았다.

scope-worker 한 개를 원래 Deployment UID/RV/full spec CAS로 replica0 했다. 첫 관찰은 Pod가 종료 중이어서 거절됐지만, 조정 harness가 Apply를 발행해 종료 중인 worker가 cluster identity403을 반복했다. 원래 scope Unknown11/namespace create_attempts0·Apply Failed/uncertain9를 보존했다. Pod 부재는 GPU/fence proof가 아니다. 현재 원래 ReplicaSet/Pod 부재와 동일 scope를 확인했고, Failed command는 owner prepare가 거절했다. 새 scope/SQL reset으로 우회하지 않았다.

현재 관리자·revision11/key로 **기존 공식 scope-reconcile**을 호출해 같은 scope의 새 Ready Apply command `360435ad-8e6c-4179-b53d-0a89ed68eb65`를 만들었다. 기존 failed command `f50acbde-4849-41a0-a98d-85440c2d43bd`와 Unknown/event 이력을 유지한다. 공식 owner prepare→execute→verify는 같은 plan/승인·단일 command/lease/current를 재검사하고 scope11객체를 정확한 GET/POST로 수용해 **Ready13**으로 전환했다. namespace `gpu-platform-p-9a97c3d7-b64558a20b06` UID `821e218b-c842-408d-903f-673e3f6b5a4e`다. 사용자 실행/예약/Credit/slot 해제·물리 권위는0이다.

owner-private UDS proxy에만 cluster-owner credential을 사용했다. Pod에 kubeconfig를 넣지 않았다. 기존 scope-worker DB 역할을 loopback→원래 API exec stdio→**고정 새 DB Service5432** TLS byte passthrough로 사용했다. DB 자체 verify-full/password·READ ONLY 사전 확인이며 localhost trust/HBA 변경·TLS terminator/원격 listener/SQL 재시도가 아니다. 실제 DB DML은 기존 공식 owner/worker 경로만 수행했다.

## 최소 worker 접근과 실제 사용자 자격

공식 worker-access 렌더가 현재 owner/DB/11UID·제품 SA/Deployment를 대조한 뒤 역할/Binding4개를 생성했다. **해당 known resourceNames GET/DELETE-only**이며 cluster-wide CREATE/bind/escalation은 없다. kube-system GET과 owned namespace/Queue/Role 등의 정확한 회수만 허용한다. active/Unknown group은 기존 중앙 검사가 보호한다. 기존 다른 pilot 권한은 변경하지 않았다.

원래 worker full spec/replica1을 CAS 복구했고 새 Pod `3438c5d7-99da-4ba5-ac19-e5e96e788d68` Ready/restart0다. 다른3제품 Pod UID·Deployment UID/Secret/API·DB/PVC와 기존 두 pilot을 보존했다. worker 재시작 뒤 원래 plan/apply key는 현재 Ready13을 반환한다. 새 user group/workload/authority/session/fact/hold/reservation/usage/ledger0이다. READ ONLY는 같은 scope의 Failed/Done command2·원래 plan/apply audit/idempotency 중복0을 확인했다.

원래 executor/workload SA UID의600초 TokenRequest를 실제 native CA/TLS로 인증해 SSR2·허용/거절 SSAR15를 수용했다. executor의 같은 namespace LWS/Pod 및 지정2node/Queue read는 허용하고 Pod create/exec·Secret read·namespace list·foreign node/Queue는 거절한다. workload 실행 권한도 거절한다. impersonation을 긍정 증거로 쓰지 않고 토큰은 memory/stdin/devshm private leaf 후 제거했다. 사용자/worker transport 설정에 이 시험 토큰을 발급하지 않았다.

원래 로컬 relay PID199586만 SIGTERM→original tool terminal0·process/listener 부재다. 현재 작업의 owner proxy는 없다. 10월9일 생성된 기존 다른 proxy 디렉터리는 metadata로 구분하고 보존했다. host/native/GPU/user workload에는 신호/삭제하지 않았다.

## 독립적으로 완료한 구현·시험과 공급 준비

owner CLI가 모든 상태 실패를 `Problem`으로 숨겨 원인을 판별하기 어려웠다. **알려진 로컬 scope Problem code9개만** 출력하고 message/details/DSN/키/token·원격/미지 code는 기존 type-only로 남겼다. 인증·상태/CAS·재시도·권한/회계 경로는 변경0이다. 신규12는 code9의 정확한 출력/비밀 제외와 미지 Problem/ValueError/RuntimeError의 type-only를 검증한다.

최종 관련4파일 **73 수집/실행/통과**·JUnit156.490초·동일 source/collection-JUnit literal ID exact·fail/error/skip0·경고2다. 전체583파일 **16,787 수집만/전수 실행0**이다. 예비61·조정 harness의 옛 Secret UID/paused 관찰·Failed owner prepare/실행 전 거절·purpose-separated token O_EXCL/import·역사적 proxy를 전역 부재로 가정한 실패는 보존하고 합산하지 않는다. 새 /tmp PostgreSQL 종료·SQL/lock63/원본11/frozen45/native70/서명 원문·기존source1,539 중 script/TEST2 외·직전49증거/private8,797를 보존했다. 보존35DB 접촉0이다. 기존 v0457 Unknown hold180·CreditExposureUncertain·등록2+6/원문/계량/usage/ledger0를 native TLS READ ONLY로 유지했다. 이전 issuer 토큰은 별도 private prior-pilot 디렉터리로 목적지를 분리했고 기존 scope 토큰을 덮거나 다른 API에 재사용하지 않았다.

현재 package708 payload에 source-bound 새 AMD/ARM whole/daemon/shim ELF6·offline wheel7/dependency31/lock export/pause archive를 기존 v6 계약으로 준비했다. upstream1409/native70 불변·양 arch 파일/target 검증·AMD fresh offline CLI smoke를 확인했다. prefix 후보 `/var/lib/gpu-platform/runtime-pilot-a33daf4d0c718a920583f3d92abee506`은 **로컬 공급물 준비이며 host 설치0**다. 기존 host570/source13·4·원문/키/old prefix는 변경하지 않았다. 과거 Frame/FD/owner를 새 권위로 채택하지 않았다.

다음 P1-O3는 **같은 v0580 설치/Ready13 scope와 이미 준비한 capsule을 재사용**해 검토된 새 prefix/host 공급과 독립 native source8/NRI/publisher의 새 API/TLS 연결을 완료한다. 빈 등록/준비를 actual 권위로 승격하지 않고 예약 전 original live custody→실제 raw/headACK/재전송/current→지원 GPU/독립 반환/기존 비영 정산·다중 노드를 수용한다. 이후 같은 설치 P2 사용자/제한 자격/복구→P3 운영/fault/backup/recovery/RC/최종 전수다. 또 새 설치/scope/공급물 재빌드 반복·선택 확대·동일 승인 재질의0이며 첫 배포판 미완료다.
