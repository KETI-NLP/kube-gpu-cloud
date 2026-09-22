# v0.168 S1 pilot 8객체 UID 저널·rollback 검토 경계

2026-09-23 KST, 기반 `ab6fb6c`, schema057.
[8객체 개별 dry-run](nri-s1-pilot-preexisting-scope-dryrun.md)에 이어 기존
`S1InstallJournal`과 `review_rollback`에 명시 v2 pilot target 모드를 더했다.
과거 10객체 `local/workstation1` 입력·저널·반환 형식은 그대로 유지한다.

8객체 모드는 등록 scope와 target의 cluster/node/boot, 두 사전 준비 namespace의
UID, target 전체 digest, 후보 manifest digest와 시도 UUID를 저널 header에
묶는다. private SQLite 저널의 불변 event/hash chain에 CREATE intent를 먼저
기록하고, 응답의 GVK·이름·namespace·UID가 일치할 때만 response를 보존한다.
재시작·경합에서도 같은 intent를 두 번 발행하지 않으며 응답을 잃은
`UnknownRequestOutcome`은 다음 객체 intent를 막는다. UID가 있는 여덟 응답을
모두 가진 경우에만 기존 reviewer가 역순 UID-precondition DELETE 모양을
제안한다. Namespace 객체가 후보에 없으므로 사전 준비 namespace 자체는
삭제 대상으로 들어가지 않는다. 8개 중 한 응답이라도 없으면 전체 삭제
제안을 비운다. target·UID·manifest 재바인딩은 중단한다.

이 경로는 **로컬 저널과 삭제 형식 검토**에 한정된다. 실제 CREATE/DELETE
호출기, 권한 재검사, live UID/child 상태 확인, 삭제 완료 판정, NRI host 등록,
allocation/fence·GPU 물리 반환 또는 중앙 usage/release·원장·Credit 변경은
없다. 합성 CREATE 응답의 UID는 실제 설치 소유권이 아니다. 저널 snapshot의
`create_authorized=false`, rollback 결과의 `claim_is_durable_install_proof=false`,
`delete_authorized=false`, `cleanup_complete=false`를 유지한다. 이름 GET 404,
Pod 종료 또는 관측 누락을 반환·재실행 차단 근거로 쓰지 않는다.

현재 H200에는 전용 두 namespace·비공유 node·Node GET 권한·host 영향 및
복구 범위·managed DB/registry가 확정되지 않았다. 다음 필수 단계는 승인
범위를 정확히 고정한 뒤 UID/자격·CAS를 갖춘 실제 CREATE/DELETE 실행 경계의
로컬 실패·재시작 시험과 격리 pilot S1 canary, 이어 독립 source 원문→기존
중앙 정산 수용이다. 기존 보존35DB는 접촉하지 않았다.

[검증 JSON](../evidence/nri-s1-pilot-eight-object-uid-journal-2026-09-23.json):
관련 6파일 **158/158 통과**(경고2), 전체 **4,487건 수집만** 했다.
실제 cluster/host/DB/GPU·회계 변경0. S1 `NotReadyForApproval`,
P1-O3/V1/V2·P2·P3 미수용이다.
