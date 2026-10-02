# v0.254 관측 relay의 동시 ACK와 archive witness 보존

2026-10-02 KST, 기준 commit `f0421b2`, DB schema062다. P1-O2의 node-side relay 재개에 필요한
기존 SQLite outbox 경쟁 처리를 보정한다. 새 전송 프로토콜·테이블·회계기·authority는 만들지 않는다.
[현재 상태](status.md), [증거](../evidence/observation-outbox-concurrency-v0254-2026-10-02.json),
[기존 실제 중앙 연결](release-observation-central-relay-v0247.md)을 함께 따른다.

이번 변경은 개발 소스와 새 offline wheel에만 반영한다. 기존 node image v0.248에는 포함되지 않았으며,
실제 제품 v0.244는 v0.250의 마지막 조회 이력이다. 이번에 제품 health나 DB를 재조회하지 않았다.
관련 시험과 native SQLite/새 PostgreSQL 성공은 실제 노드 ACK·영속 PVC/archive·GPU 정산 수용이 아니다.

## 재현한 결함과 보정

기존 flush는 원격 조회 전에 ACK 부재를 읽고, 응답을 받은 뒤 그 판단으로 INSERT했다. 같은 directory를 쓰는
두 relay가 같은 receipt를 받으면 UNIQUE 위반으로 한쪽이 실패했다. 원격 I/O 중 다른 relay가 quarantine을
저장해도 이전 판단으로 ACK를 기록할 수 있었다. 세 번째 재현은 archive witness의 비교와 INSERT OR IGNORE가
분리돼 있어 writer lock 없이 과거 상태를 비교한다는 것이다. fixture의 receipt shape 오류를 먼저 고친 뒤
이 세 경계의 실패를 확인했다. 다른 실제 장애의 원인이라고 일반화하지 않는다.

ACK 저장은 짧은 BEGIN IMMEDIATE transaction에서 현재 quarantine·원문 결합·기존 receipt를 재검사한다.
같은 receipt는 추가 쓰기 없이 성공하고, 다른 receipt는 기존 bytes를 덮어쓰지 않으며 quarantine을 보존한다.
delivered는 해당 relay가 새로 내구 ACK를 저장한 건수다. 20개 relay가 같은 항목을 처리해도 합계는1이다.
중앙 append 자체가 동시에 호출될 수 있으므로 중앙의 기존 멱등 수신을 그대로 사용한다.

archive는 원격 descriptor·bundle의 원문/서명/hash/bytes를 기존 계약으로 검사한 뒤 짧은 writer transaction에서
현재 quarantine와 최신 witness를 비교·저장한다. store/archive 신원 변경이나 상태 역행을 INSERT OR IGNORE로
묵살하지 않는다. Hot/ArchiveIntent도 현재 witness보다 과거 상태인지 잠금 안에서 확인한다. 기존 immutable
trigger와 witness의 단조 상태는 유지하며 raw purge나 local GC를 수행하지 않는다.

원격 HTTP/CA/권한 처리는 SQLite writer transaction 밖에 있다. 중앙 source/revision/currentness 재검사는 기존
중앙 API가 담당한다. 이 보정의 로컬 직렬화는 클러스터 fence나 분산 권한을 만들지 않으며 ACK를 현재 observer의
생존 증거로 해석하지 않는다. 다른 writer의 lock timeout은 통신 성공이나 충돌 확정이 아니라 재개 가능한 실패다.

## 실패와 재시작 검증

신규20건은 native SQLite와 기존 중앙 API/새 `/tmp` PostgreSQL을 사용한다. 중앙 응답을 합성한 시험과 native
중앙 수신 시험은 구분한다. 최종9파일222/222(271.39초·exit0·실패/오류/건너뜀0·경고2), 전체5,638 수집만
(1.41초)이다. 이전의3/14/15통과는 이 최종 합계와 겹치므로 더하지 않는다. 소스는 최종 관련 실행 중 바뀌지 않았다.

- 같은 항목20개 동시 relay와 reopen에서 ACK1·raw1, 추가 POST 없는 receipt lookup 재개를 확인한다.
- 중앙 API의20개 동시 relay에서 raw/receipt1·head1과 활성 Credit hold·예약·원장·quota 불변을 확인한다.
- 응답을 기다리는 동안의 quarantine와 서로 다른 receipt ID/decision을 거절하고 기존 bytes를 보존한다.
- ACK와 witness의 INSERT 전 실패·commit 전 실패·commit 후 응답 유실을 주입한다. rollback 또는 내구 결과를
  reopen에서 대조하며, 후속 실패를 이유로 raw를 삭제하거나 기존 receipt를 교체하지 않는다.
- native writer contention, remote I/O의 transaction 부재, archive 비교 시 transaction 보유를 검사한다.
- 별도 Python 프로세스가 ACK commit 뒤 close 없이 exit73으로 종료된 뒤에도 receipt1과 raw를 보존한다.
- archive의20개 동일 witness 재전송, store/archive 교체·상태 역행·quarantine 거절을 확인한다.

INSERT/commit 오류는 합성 fault injection이며 실제 전원 상실이나 디스크 고장 실측으로 표시하지 않는다.
별도 프로세스 종료는 실제 local 재시작 경계지만 노드 재부팅이나 live NRI의 연속 관측 수용이 아니다.
테스트가 원문을 보존했다는 사실도 운영 archive의 외부 custody/RPO/RTO를 대신하지 않는다.

## 실제 환경 조회와 유지한 경계

기존 승인 대상의 공식 read-only probe로 kube-system·system/trial namespace와 workstation1 node UID/boot·Ready를
두 round 대조했다. pinned 대상과 일치했고 cluster 쓰기·host 변경·Secret/DB 접촉·GPU 실행은0이다.
이 조회는 subject/create 권한·격리·GPU 점유·host socket/journal·현재 제품 건강을 검증하지 않는다.
probe 성공을 새 작업 승인으로 확대하지 않는다.

SQL001..062·uv.lock·동결45·원본11 hash를 유지한다. 보존35DB를 시작하거나 migrate하지 않았다.
기존 Unknown 예약/Credit/call slot과 보호 source/key/outbox를 수정하지 않는다. 실제 자격/API CA·client trust
복구와 별도 archive storage/API 변경의 승인 응답은 계속 필요하다. 목표 자동 계속 메시지는 승인 응답이 아니다.

## 다음 필수 개발과 시험

다음 실제 선행 작업은 승인된 current 대상/route에서 기존 공식 복구 운영자를 적용하고 옛 자격 거절·새 TLS/역할·
전체 client trust/custody와 제품 복귀를 수용하는 것이다. 이후 배포할 artifact는 이번 변경을 포함한 source/wheel/
image bytes를 다시 대조해야 한다. 기존 v0.248 image가 이번 소스와 일치한다고 표시하지 않는다.

별도 승인 범위의 영속 PVC/archive identity·raw witness·same-store API 재시작, 실제 노드 원본 ACK/재전송/재개,
사용자 실행 전체 source/rank/Pod UID·철회/epoch/Gap/currentness를 수용한다. 이어 독립 allocation/fence 출처와
same-attempt 비영 usage/release·원장·Credit, 지원 GPU·같은 설치 P2 사용자 여정·P3 배포/복구/RC를 완료한다.
30초 진단 수신을 전체 사용자 실행으로 대체하거나 과거 Unknown을 새 source로 소급 증명하지 않는다.
