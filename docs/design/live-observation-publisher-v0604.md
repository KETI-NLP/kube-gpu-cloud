# v0.604 — live 관측 원문의 bounded publisher

기준 `8943816` / schema062. [직전 실행/관측 연결](runtime-serving-original-barrier-v0603.md), [검증](../evidence/live-observation-publisher-v0604-2026-10-12.json). 종료한 outbox의 재조회 수용과 살아 있는 관측기 원문 게시를 분리한다. 새 authority·회계·API·SQL은 만들지 않는다.

## 실제 연결 준비에서 확인한 차이

기존 `prepare_observation_node_relay.relay_existing()`은 고정 outbox SHA/retained head·닫힌 writer를 검사하고 **이미 중앙에 있는 receipt만 조회**한다. `ReadbackOnly.append_batch()`는 원문 POST를 거절한다. 이것을 live source의 첫 원문/ACK 게시에 사용하면 v603 paired live Ready를 충족하지 못한다. 해당 기존 계약은 완화하지 않았다.

기존 `ObservationOutbox.flush()`는 이미 네트워크 호출 전 행을 `fetchall()`로 읽고 cursor를 해제하며 lookup-before-POST를 수행한다. 이 부분은 변경하지 않았고 동시 callback 쓰기 시험으로 검증한다. 필요한 보정은 **원래 producer가 만든 outbox만 여는 consumer 모드**와 bounded 게시 실행/계획이다.

## 구현

`ObservationOutbox(..., existing_only=True)`는 절대 경로·기존 private directory/DB·완전한 현재 schema·같은 등록 원문·DELETE journal mode를 확인하고 SQLite `mode=rw`로 연다. mkdir/DB 생성·schema 복구/초기화·scope insert·signing key를 금지한다. 기본 observer constructor와 기존 closed relay 계약은 유지한다. archive witness/ACK와 원문 검증은 기존 메서드를 재사용한다.

`scripts/publish_live_observation.py`는 원래 directory/DB inode와 불변 등록을 유지해 원래 signed rows를 `flush(verify_archives=True)`로 게시한다. Source-only credential·현재 인증된 중앙 session/receipt·archive witness·불변 ACK·quarantine을 재사용한다. 한 cycle의 오류는 전파하고 POST를 자체 재발행하지 않는다. commit 뒤 응답 유실은 같은 내구 outbox의 다음 cycle/재시작에서 receipt lookup으로 복구한다. 정상 callback tail 증가는 허용하며 signing key를 읽지 않는다.

게시 창은 1..150초이며 끝나면 **publisher 자신의 DB/FD만 닫는다**. NRI observer·socket lease·native owner는 닫거나 변경하지 않고 Gap·반환/정산을 생성하지 않는다. 원래 canary가 남긴 Gap은 그대로 게시·보존하고 Ready가 아니라고 판단한다. timer 종료·publisher Pod 종료를 GPU 반환이나 Unknown 해제로 해석하지 않는다.

`scripts/render_live_observation_publisher.py`는 독립 plan만 만든다. source scope·node UID/boot·API/relay namespace UID·CA·격리 selector·duration을 검사한다. 원래 승인된 **system namespace**에 immutable source-only Secret·publisher 전용 egress·CPU Pod를 두고, API namespace에는 이 Pod label에서 8443만 허용하는 ingress policy를 만든다. DNS/API 이외 egress·hostNetwork/hostPID/IPC·SA token·capability·GPU·RBAC0이다. nonroot10001/RO/dropALL·Memory private credential·원래 정확한 outbox 디렉터리 RW만이며 signing key/host root를 mount하지 않는다. hostPath는 `Directory`이며 원래 canary의 초기화 완료를 **현재 읽기로 확인한 뒤** 생성해야 한다. 새 outbox를 먼저 만들지 않는다.

이 plan은 아직 실제 적용되지 않았다. 각 source의 객체4만 같은 승인·현재 권한/namespace/node/boot·known UID/RV journal으로 생성/정리하고, native 원본/원문/PVC/키와 이전 Unknown을 보존하는 연결을 마쳐야 한다. 기존 v601 공급 이미지에는 consumer open 모드가 없으므로 hotpatch/기능 재표시하지 않는다. 같은 frozen 입력으로 준비한 최신 후보2를 실제 공급해 사용한다.

## 실제 환경 확인과 시험 수준

원래 Rancher subject/CA/cluster·system/user namespace·두 node UID/boot·제품4 Deployment/API·DB Pod/Secret UID/spec/Ready를 현재 GET으로 대조했다. 같은 issuer/key/subject의 로컬 token2만 갱신하고 원래 API에 임시 loopback pinned TLS를 연결해 **같은 Draft1·배치 generation1/profile expected Reserved2·Ready13 scope·budget/quota·current dependency check**를 읽었다. 첫 잘못된 수동 GET URL은 효과 없이 거절됐으며 원래 tunnel terminal 뒤 공식 `user_workload_policy()` GET으로 정정했다. 두 temporary tunnel만 자신의 원래 Popen에서 종료했다. native 실행/반환 기록이 아니다.

공식 readonly host input collector는 양 노드의 현재 boot/kubelet/file/native root를 읽었고 original native FD 취득/host write0이다. CNI의 양 노드 외부 credential 회전을 원래 CA·Canal/SA/Service UID·current native TLS principal로 확인해 **SHA-only 변화**로 기록했다. 원문 자격 출력·복사·CNI 실행/host 변경0이다. 이를 cached SHA를 무조건 허용하는 근거로 사용하지 않는다. 실제 reserve/신규 LWS/source/NRI/GPU·managed DB 직접 연결/DML·권한/Secret/host 변경0·기존 pilot/Unknown 변경0이다.

새 `/tmp` PostgreSQL/API/SQLite/archive에서 동시 writer callback·원래 signed POST/ACK/archive·commit 후 응답 유실/reopen·Gap 보존·bounded 종료·생성/repair/signing 금지·source/inode 교체·plan의 제한된 영향과 embedded CLI를 시험한다. NRI/Kubernetes/native 양성은 TEST다. TEST 프로세스 startup과 짧은 operation timeout은 명시 TEST-only marker로 분리하며 실제 native timeout/권한은 변경하지 않는다. 최종 같은 소스 관련/전체 수집·실행·통과, 예비 실패와 offline artifact 수준은 검증 JSON을 따른다.

SQL001..062/uv.lock·원본11/frozen45/native70·서명·직전 증거72를 보존한다. 보존35DB 접촉0이다. offline 빌드는 기존 cached backend/dependency/base/OS patch·frozen lock만 사용하며 현재 제품 wheel7/payload709를 대조한다. 개발 호스트 AMD CPU smoke/ARM artifact 검증은 실제 클러스터 공급/GPU 수용이 아니다. 같은 완료 AMD archive verifier의 tag/digest·tuple 매핑 거절은 보존하고 재빌드/guard 완화 없이 정정한다.

## 미완료 조건과 다음 필수 개발·시험

실제 읽기 시 scope 만료는 **2026-10-12T13:42:52.153424Z**였다. 이후 작업 전에 현재 API의 scope/정책/배치/실행 deadline을 다시 읽어야 한다. 이 시각을 임의 연장하거나 만료한 metadata로 reserve/native 시작하지 않는다. 필요한 수명 갱신/복구는 기존 공식 API와 현재 권한·CAS·승인 범위에서만 처리하며 Unknown/hold/slot을 해제하지 않는다.

다음 P1-O1/O2/O3는 준비한 최신 후보2의 실제 TLS/import/ref-content/CPU smoke/UID cleanup → live publisher4×2의 실제 current/UID journal 연결 → **한 fresh original 수명**의 same Draft reserve/actual scheduled member/원래 prospective source·paired published/live Ready/whole/GPU/독립 반환·기존 비영 정산이다. 종료형 relay나 이미 닫힌 FD를 재채택하지 않는다. raw/ACK 유실·재전송·재시작/current·다중 노드 → 같은 설치 P2 공식 API/CLI/worker/자격/복구 → P3 장애/backup/restore/runbook/RC·고정소스 전수 실행이다. **첫 배포판은 미완료**이며 선택 범위를 늘리지 않는다.
