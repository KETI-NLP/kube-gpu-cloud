# v0.597 — 빈 native-runc 최초 준비·양 노드 실제 수용

기준 `5994a3c` / schema062. [직전 독립 읽기](runtime-first-input-collector-v0596.md), [검증](../evidence/runtime-native-root-first-acceptance-v0597-2026-10-12.json), [최신 상태](status.md). P1-O3의 같은 prefix에서 실제 확인한 native-runc 부재2를 처리했다. 새로운 runtime/source/epoch/회계/권위는 없으며 목표 active·첫 배포판 미완료다.

## 최초 준비 계약과 로컬 구현

`scripts/prepare_runtime_native_root.py`는 기존 승인 host mount의 빈 실행 디렉터리를 최초 준비하는 trusted installer다. prefix·원래 manifest SHA·state parent pin·kernel boot를 입력받아 기존 dirfd/조상 symlink 거절·UID/GID/mode0700·bounded SHA/내용 metadata·current pin을 대조하고 **`mkdir(native-runc,0700)`을 단 한 번** 수행한다. 원래 child FD·empty·pin·fsync(child,parent)·named child/parent와 boot/manifest를 다시 검사한다. atime를 내용 변경으로 취급하지 않으며 원래 inode/mtime/ctime·single-link/non-writable 조건은 유지한다.

existing/partial/symlink/file·응답 유실 이후 restart는 EEXIST로 거절한다. 실패 후 만든 bytes를 삭제/재생성/수리하거나 새 owner로 채택하지 않는다. 생성 marker는 역사적 설치 receipt이며 live custody·NeverAllocated·allocation/fence/release/회계 권위가 아니다. 기존 중앙 usage/release·원장/Credit·현재 권한/CAS/멱등성/불변 이력·원자 회계/감사는 변경0이다.

신규20 TEST는 최초 empty0700·권위 false, existing/partial/응답 유실/symlink/file 보존, boot/manifest/parent inode/owner/group/mode/shape/bool/prefix 사전 drift의 생성0, concurrent winner1, 생성 뒤 boot/manifest/parent/fsync 실패의 원문 보존/restart 거절·parent symlink를 다룬다. 기존 NRI parent/공식 FIRST reader/live driver/template/route/CRI peer와 최종 관련7파일 **239 수집/실행/통과**, literal JUnit exact·failure/error/skip0·경고2·source1551 전후 동일이다. focused20은 최종에 합산하지 않는다. 전체590파일 **17,052 수집만/전수 실행0**·새 /tmp fixture/PG 잔존0·보존35DB 접촉0이다. 정적 design/OpenAPI/CRI/ruff/format/target mypy/diff는 별도 기록한다.

## 승인 대조와 실제 양 노드 수용

같은 Rancher subject/cluster/node UID·boot/helper·격리 system namespace UID·제품4 full spec/Ready·API/DB/Secret·Ready13 scope11·원래 source8r2/image/host를 재검사했다. 기존 **RW platform-parent 승인**을 같은 prefix의 exact **`state` RW**로 좁히고 원래 manifest File은 RO로 mount했다. 기존 offline AMD image586/ARM observer588의 새 CPU Pod2/deny-all policy2만 사용했다. root UID/GID·dropALL·NNP·RuntimeDefault·read-only rootfs/기존 승인 Unconfined·Never·deadline60/종료5이며 **hostPID/hostNetwork/추가 capability/token/network/GPU/새 RBAC/광역 신호0**이다. 원래 kubelet 설정·socket·NVIDIA/CNI/native daemon·키/원문은 변경하지 않는다. 안전 검토가 이 같은 승인 범위의 작업을 허용했으며 새 승인 질문은 하지 않았다.

첫 NetworkPolicy dry-run2는 Kubernetes가 빈 ingress/egress 배열을 생략해 strict subset 비교에서 거절됐다. 원래 plan/dry-run/exit1을 보존했고 당시 **영속 POST0·host 효과0**이다. Pod 생성 receipt가 없는데 예비 observe를 호출한 wrapper2도 로컬에서 종료·효과0이다. 같은 정책의 `policyTypes=[Ingress,Egress]`와 rule 부재라는 표준 **deny-all** 표현만 정정해 같은 대상의 dry-run4·실제 **POST4**(정책2/Pod2)를 수용했다. 완화한 네트워크 allow·matcher나 새 대상/프로젝트는 없다. 원래 실패를 성공으로 덮어쓰거나 uncertain CREATE를 재발행하지 않았다.

원래 UID Pod2의 **terminal exit0/restart0·정확한 imageID·script SHA·boot/parent/manifest/created pin·authority false marker**를 수용했다. 각 node의 native-runc root0/group0/0700 생성은 실제 host 효과2다. 생성 script는 검토한 operator installer source를 Pod command로 실행한 것이며 host ELF/package를 교체하거나 이것을 새 native 실행 출처로 표시하지 않는다.

독립 기존 helper의 공식 read-only collector가 **정리 전2/정리 후2** 원래 manifest/caller/PID1/kubelet/socket·동일 root inode/0700/empty를 다시 확인했다. 이번 CPU Pod2를 먼저, 정책2를 다음에 원래 UID/RV/current permission/spec 조건으로 DELETE하고 독립 GET의 정확한4개 부재를 확인했다. host root2와 원문/PVC/source/키는 **보존**했다. 임시 API 객체는 설치 plan으로 재구성할 수 있지만 기존 UID 자체는 복구할 수 없다. 이 부재를 사용자 실행의 물리 반환이나 Unknown 해제로 해석하지 않는다.

최종 same-install current/API·native DB TLS `READ ONLY`는 제품4/Secret/PVC/DB UID·Ready13/source8r2/current·원래595파일 SHA·중앙 raw/session/fact/group/usage/settlement/ledger0·기존 Unknown hold180을 유지한다. API/worker image586/source25ea357·ARM588·원래 host/parent·issuer/key/등록은 불변이다. token 재발급·reserve/prepare/route/start·사용자 LWS/NRI/GPU·SQL DML0이며 보존35DB는 접촉하지 않았다. SQL/lock63·원본11/frozen45/native70/서명 원문·직전65증거/private12,425을 검증해 보존했다.

## 다음 필수 구현·실제 시험

**root 준비는 완료됐으므로 mkdir/이미지/source/권한을 반복하지 않는다.** 다음 P1-O1/O2/O3는 같은 설치·Draft1·Ready13·source8r2·image·host/root pin을 재사용해 **fresh original manager/primary/kubelet/credential FD 수명과 실패 원복을 예약 전에 연결**하는 것이다. 이미 닫힌 v569/v575 owner/FD를 재채택하지 않고 원래 kernel current·transport·scope/배치/현재 권한을 다시 심사한다. 최초/부분/응답 유실 원문은 보존한다.

이어 수정된 operator admission→actual Submitted/scheduled member·node-observer-v2 publisher/observer Ready를 첫 Create/Start 전에 연결→실제 GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 반환/기존 비영 usage/release·원장/Credit 정산·다중 노드→same P2 사용자/자격/복구→P3 fault/backup/restore/RC/고정소스 전수 실행이다. root exists/empty·Pod 성공·서명·ACK를 물리 권위로 승격하지 않으며 같은 승인 재질의·Unknown/SQL 우회0이다.
