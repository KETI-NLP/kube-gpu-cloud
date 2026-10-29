# v0.430 metadata-only node parent 종료와 닫힌 기동 진단

후속: [독립 정리의 existing-only S1](independent-stop-existing-s1.md)·[441건 검증](../evidence/independent-stop-existing-s1-2026-10-29.json)이 기존 CLI를 그대로 재사용하며 대체 store 생성/초기화를 막고 실제 로컬 CPU 부모 소실/EOF·writer 대기·두 CLI 경쟁·Job 유실/Unknown 보존을 검증했다. Root/PID1/unit/cgroup/JobRemoved 양성은 TEST이며 실제 GPU/whole-host 수용이 아니다. 아래는 당시 이력·최신 [status](status.md)를 우선한다.

기준 `76821cee7696fc8d2f941410726248cac7cd4032`/schema062.
최종 결과는 [검증](../evidence/runtime-node-parent-cleanup-v0430-2026-10-08.json)을 따른다.

## 해결할 실제 연결 문제

v429 actual은 parent/creator/daemon Known 뒤 CLI exit1·원래 daemon Owned Exited0으로 끝났다.
구체적으로 owner 생성, admission 구성/연결, current 중 어느 단계가 거절했는지는 기존 원문만으로 확정되지 않는다.
Go booted 메시지나 CNI 누락 warning은 Ready나 원인 증명이 아니다. 원래 죽은 owner를 재기동/채택하지 않는다.
Known parent를 정리하려고 GPU inventory·creator StopUnit 결과를 가짜로 만들지도 않는다.

## 기존 S1과 original job을 재사용하는 종료 계약

명시 `--stop-node-parent PRIVATE_FILE`은 bootstrap startup v4·execution null만 받는다.
원래 scope/header/attempt/manager/daemon 선언과 private startup/S1 directory/file custody를 대조한다.
읽기 전용 확인 후 동일 S1을 열고 원래 기록의 GPUHostRecoveryPlan으로 별도 현재 actor를 묶는다.
현재 original PID1·approved manager/libsystemd·exact parent Id/Description/InvocationID·cgroup inode를 검증한다.
원래 creator의 현재 부재나 재사용 PID를 소유권/종료 증거로 사용하지 않는다. bootstrap token/HTTP/source도 열지 않는다.

다음 모두를 요구한다: 명시 node-bootstrap, metadata-only daemon 요청의 header 일치,
원래 parent/creator/daemon 응답 Known, 원래 daemon stop intent·Exited0, GPU reference/root/creator-stop 등의 별도 효과 없음.
실제 현재 parent의 held original cgroup FD와 fresh path identity에서 `cgroup.events populated 0`을 확인한다.
populated는 subtree의 현재 실행 process 없음이라는 **control 전제**일 뿐 GPU 반환·독립 fence 증거가 아니다.
마지막 느린 PID1 조회 뒤와 intent 뒤에도 empty/current를 다시 검사한다. malformed/duplicate/oversized 원문은 거절한다.

원래 creator stop 엔진의 동일 subscribe→intent→one StopUnit→accepted job→JobRemoved→result를 공유한다.
새 NodeParentStopIntent/Job/Result는 기존 S1 hash chain·BEGIN IMMEDIATE·worker pinned connection/CAS에 추가한다.
새 schema/DB migration/source/key/회계기는 없다. 같은 snapshot에서 GPU 관련 이벤트와 metadata 종료를 혼합하지 않는다.
intent가 기록되면 원래 host admission도 차단한다. daemon stop 이후 GPU reference 추가 거절도 그대로다.
기존 GPU parent 종료는 여전히 original GPU graph·모든 member lease/head·중앙 Owned·creator job 전제를 요구한다.
이 node 경로는 그 경로의 빈 inventory 예외가 아니며 root detach나 GPU 반환/정산 권위를 주지 않는다.

응답 유실·timeout·intent 뒤 조건 변경은 Unknown을 보존한다. 새 session/actor는 absence나 matching metadata로 채택/재호출하지 않는다.
동일 원래 accepted job/listener는 지연된 원래 결과를 기록할 수 있다. terminal negative result는 실패 그대로 멱등 replay한다.
이미 기록된 원래 결과의 재조회에는 현재 unit 존재를 요구하지 않지만, 이것은 새 효과·물리 반환 허가가 아니다.
현재성 재검사·원자 감사/회계·중앙 usage/release/원장/Credit과 기존 Unknown/slot은 유지한다.

## 기동 실패 진단 경계

product 코드의 닫힌 단계 이름만 `RuntimeGPUHostStartupDiagnostic` stderr 원문으로 남긴다.
parent/creator/handle/daemon-inputs/intent/spawn/response/owner/admission/bind-admission/current/ready를 구분한다.
exception 텍스트·traceback·token·임의 caller 값을 출력하지 않고 authority는 false다.
원래 Owned abort 전에 기록하며 진단 전달의 OSError가 원래 종료를 막지 않는다.
기존 startup wire와 generic unavailable 메시지는 유지한다. 진단은 Ready/source/fence/반환 증명이 아니다.
기존 v429 실패에 새 단계 기록을 소급 적용하지 않는다.

## 검증과 다음 작업

로컬 시험은 실제 /tmp SQLite/CAS/불변 이력과 original file/FD를 사용하되 PID1/unit/cgroup/job 양성은 TEST다.
범위: 정상/부정 job, absent/foreign generation, 현재 populated/원문 오류, intent 후 경쟁,
16 intent writer 단일 승자, accepted reply/result 유실·same listener/새 session 거절, readonly restart,
legacy/rootful/GPU/root/unknown/nonzero 종료 거절, CLI 단계·비밀 비노출과 기존 GPU/creator 복구 회귀.
고정 source1,310·관련12파일 source/새7제품31의존성 prefix 각각 **372 수집/실행/통과**·신규44 양쪽 통과다.
원래4 Popen씩 모두 terminal, 실패/오류/skip0·raw 사례 ID 동일, 제품 module381은 새 prefix다.
632payload·별도 -I import·Ruff/format1,146/mypy556·SQL+lock63/원본11/동결45/native62/history·v429 private304 대조가 통과했다.
TEST dependency/peer bridge는 남으며 all-child wheel-only 공식 사용자 여정은 아니다.
전체454파일 **11,550은 수집만**·전체 실행/통과0·공식 offline 사용자 여정 재실행0·DB 접촉0이다.
초기67/68 help 호환1 실패, 교정 예비76/80 TEST capsys/os.write capture4 실패, 타입 union 지적은 별도 보존했다.
각 원래 예비 process가 terminal인 뒤 help 호환·capfd·annotation을 교정하고 최종 고정 소스/설치본을 검증했다.

## 실제 pilot 종료 결과와 정리

같은 cluster/두 node UID·boot/Ready·helper·namespace·운영자/API350를 효과 전후 대조했다.
동일 승인 hostPID/Unconfined/세 capability/RO host/RW exact parent로 nonprivileged 임시 Pod 하나를 사용했다.
hostNetwork·SA token·GPU resource·새 NetworkPolicy/RBAC/Secret/자격 복사·resolver/hosts 변경은 없다.
새632 payload/27 entrypoint/원래 image를 고정 hash leaf에 한 번 설치했고 old installation/pin/history는 보존했다.
actor 프로세스만 원래 host cgroup view에 진입했으며 Pod mount view·host/PID1 namespace 설정은 바꾸지 않았다.

원래 v429 attempt/S1/head·parent/creator/daemon Known·daemon Exited0·같은 original parent의 현재 empty FD를 검증했다.
새 명시 CLI에서 **원래 parent StopUnit1과 같은 PID1 stream의 JobRemoved done**을 기록했고 CLI exit0·새 S1 Unknown false다.
NodeParentStopIntent/Job/Result만 같은 S1에 추가됐고 원래 parent/creator/daemon 이벤트/응답과 daemon log hash는 불변이다.
새 owner/daemon·creator StopUnit·GPU/NRI/BPF/CNI·user LWS·비영 중앙 정산은 이번0이다.
별도 RO query의 parent GetUnit `_MissingUnit`은 진단 sample이며 종료 증거는 원래 job 결과다. 부재를 물리 반환/fence로 쓰지 않는다.
Known UID `d7e02555-bcae-44c2-adca-370fcb24021e`의 임시 Pod만 조건부 정리했다.
영속 resource 변경은 Pod create1/delete1·별도 dryrun1이며 host exec 전체 수는 추정하지 않는다.
새 prefix·원래 S1/로그·bpffs mount4635/pin·부분 이력을 보존하고 API/worker/DB rollout·보존35DB 접촉0을 유지했다.
actual node 설치/정리와 API350/실제 GPU/공식 사용자 여정 수용은 다르다. v429 거절 원인은 소급 확정되지 않는다.

다음은 원래 metadata parent의 종료 결과를 확인한 뒤, 현재 환경에서 닫힌 단계 진단으로 새로 승인된
node-bootstrap의 거절 지점을 확정하고 정식 entrypoint의 host cgroup/TLS 환경 계약을 수용하는 것이다.
기존 Known/Unknown journal과 source 이력을 보존하며 matching metadata 채택·가짜 GPU 참조·SQL 우회는 없다.
이어 적격 원래 source/session·signed first/restore custody·user LWS → 실제 GPU/whole-owner/
독립 fence/전체 반환/기존 중앙 적격 비영 정산·지원 멀티노드 → same P2→P3/RC·최종 전체 회귀다.
첫 배포판은 미완료이며 동일 승인 host 조합은 다시 묻지 않는다. CNI NET_ADMIN/NET_RAW는 이 승인에서 추정하지 않는다.
