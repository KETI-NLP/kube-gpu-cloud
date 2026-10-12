# v0.608 — 원래 observer 초기화와 publisher 중앙 현재성 연결

기준 `67089f3` / schema062. [검증](../evidence/original-outbox-publisher-current-v0608-2026-10-12.json). 증거일은 UTC 2026-10-12, 작업 중 한국 날짜는 2026-10-13이다.

## 구현과 경계

`scripts/publish_live_observation.py:inspect_prefix`는 기존 outbox를 existing-only/no-create/no-repair/no-signer로 연다. signed chain/session/Synchronize hash·quarantine·Gap과 inode/current를 확인한다. 게시 검사는 기존 authenticated central source/archive/head/ACK 경로를 읽고 전후 current를 확인한다. SQLite snapshot은 network 전에 해제하며 flush/ACK/signing-key/outbox 변경0이다. 정상 callback tail 진척과 Gap/철회를 구분한다.

`scripts/observer_outbox_reader.py`는 원래 NRI journal/UID/spec/image/ready receipt·현재 subject/exec 권한을 전후 확인한다. 초기화는 원래 observer 내부 private ready 파일과 signed SQLite만 읽는다. stdin에는 public registration/정확한 코드·원래 session/seq/hash를 보내며 platform token/CA·signing key·admin kubeconfig를 보내지 않는다. observer의 기존 NetworkPolicy가 native Kubernetes API만 허용하므로 중앙 플랫폼 접근이나 새 egress를 요구하지 않는다.

게시 현재성은 같은 initialized observer를 다시 확인하고 원래 publisher의 같은 UID/spec/Running을 전후 확인한 뒤 해당 Pod에서 읽는다. publisher의 자기 기존 `/private` token/registration/pinned CA만 사용한다. 응답은 bounded/중복 JSON 거절·identity/seq/hash·uploaded0/ACK writes0·authority false를 확인한다. publisher Running은 그 자체로 ACK/현재성·allocation/fence 증거가 아니다.

`scripts/runtime_live_publisher_link.py`는 같은 등록/node/system namespace를 기존 publisher journal에 묶는다. 각 최초 CREATE는 original initialized prefix를 재검사하고, 응답 유실은 기존 GET/recover로 관찰해 POST를 반복하지 않는다. v603 barrier의 published-prefix callback은 cache bool 대신 실제 reader를 부른다. 원래 UID 정리는 live observer/source/node 건강과 분리하며 기존 current 정리 주체·UID/RV precondition을 유지한다.

기존 중앙 usage/release·원장·Credit·현재 권한/CAS/멱등·불변 이력/원자 회계 유지다. 새 endpoint/SQL/source authority/회계/RBAC/NetworkPolicy/host 변경0이다. 기존 이미지는 재빌드·재설치하지 않았고 operator reader의 embedded code 연결을 해당 이미지 전체 업데이트로 표시하지 않는다.

## 실제 결과와 시험

같은 source1569 관련12파일 **450 수집/실행/통과**·신규14·fail/error/skip0·경고2·JUnit335.85초·collection/JUnit exact다. 전체599파일 **17,322 수집만/전수 실행0**이다. local CPU subprocess에서 원래 ready 파일/signed SQLite 초기화를 읽고 SHA 무변경을 확인했다. fresh /tmp PG/API/outbox에서 publish 전후 현재성·Gap·wrong head/remote failure·무ACK 쓰기를 시험했다. 실제 NRI/serving lifecycle 양성은 TEST Kubernetes이고 UID/subject/response race·pending·응답 유실/GET-only 복구·observer 없는 정리를 시험했다. 초기 TEST indent/bytes/잘못된 fixture 대상/누락 import 오류는 보정했으며 초기 결과를 최종 수에 합산하지 않는다.

실제 cluster 작업은 기존 제품/Secret/PVC/API·DB UID/Ready·두 node boot/helper·native source8r2/원래 host SHA·managed gp_api verify-full TLS READ ONLY 중앙0·현재 Ready5/policy3/placement2/같은 Draft1/예산 GET-only 재검사다. source8의 NodeScope는 user ServingScope와 다르므로 user scope 교체만으로 source/key/epoch 회전0이다. NRI source의 실제 group/Pod binding은 별도로 필요하다. catalog10은 v606에서 이미 수용돼 이번 중복 설치0이다. 새 실제 observer/publisher/NRI source/reserve/user LWS/native whole/GPU/반환/비영 정산0이다.

새 /tmp PG 종료/정리·35DB 접촉0·SQL001..062/uv.lock63·원본11/frozen45/native70·서명 원문/직전76증거 보존이다. TEST/local 양성·API404/Pod 종료/ACK를 GPU 물리 반환이나 fence 권위로 해석하지 않는다. Unknown/hold/slot 수동 해제0·첫 배포판 미완료·goal active다.

## 다음 개발·실제 시험

현재 유효 scope/Draft/placement/member 권한/native source8/공급 이미지2를 재사용해 예약 전 original 전체 수명과 실패 원복을 준비한다. actual member/NRI binding/source/observer/publisher·v603 direct-parent/v600 순서를 연결하고 paired published/live Ready→whole/Create/Start/GPU→독립 반환/기존 비영 중앙 정산을 한 fresh 수명에서 검증한다. 실제 raw/headACK 유실/재전송/재시작/current·다중 노드→same P2 공식 API/CLI/worker/자격/복구→P3 장애/backup/restore/runbook/RC·고정소스 전수다. 준비/RBAC/이미지/standalone 수용을 반복하지 않는다.
