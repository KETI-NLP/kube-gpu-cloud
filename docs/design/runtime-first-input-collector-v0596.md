# v0.596 — 예약 전 원래 입력의 공식 읽기 수집기·양 노드 실제 검증

기준 `8e9cfb4` / schema062. [직전 권한 수용](catalog-native-permission-acceptance-v0595.md), [검증](../evidence/runtime-first-input-collector-v0596-2026-10-12.json), [최신 상태](status.md). P1-O3 예약 전 실제 입력을 역사적 private 도구 대신 검토 가능한 저장소 도구로 옮긴다. 새로운 runtime/회계/권위·제품 package/host 공급은 없다. 목표 active·첫 배포판 미완료다.

## 실제 거절과 구현

같은 cluster/node UID·boot/helper·제품4 full spec/UID·API/DB/Secret·Ready13을 재검사했다. 기존 source586/payload709/host prefix에서 역사적 입력 reader를 읽기 전용 실행한 결과 ARM은 성공했고 AMD는 `original()`의 읽기 후 전체 `os.stat_result` 비교에서 거절됐다. 원래 로그/exit1을 보존한다. 전체 stat 비교는 읽기 자체로 변할 수 있는 atime까지 내용 변경으로 취급하는 구조 결함이며, 당시 실패가 어느 파일/필드의 변화였는지는 원래 로그만으로 확정하지 않는다. 예비 root reader는 AMD 성공 입력이 없어서 로컬에서 종료했고 host 효과0이다.

`scripts/probe_runtime_pre_reservation_inputs.py`는 이미 승인된 host interpreter/helper에서 사용하는 **읽기 전용 FIRST 입력 수집기**다. stdin에는 prefix·manifest SHA·boot ID 세 필드만 받는다. strict JSON/중복 키 거절·4096byte·root/interpreter/고정 host 경로·manifest/ELF/caller/원래 PID1/cgroup namespace·현재 kubelet/socket/runtime handler·native root 검사를 수행한다. 자격이나 미래 group/Pod/CID·binding·nonce를 입력받거나 만들지 않는다.

파일 읽기는 기존 `opened`로 모든 조상 symlink를 거절하고 원래 dirfd-relative FD를 사용한다. 64MiB/원래 kubelet128MiB 한도·root UID/GID·regular/single-link/non-writable/non-setid·완전 SHA·dev/inode/mode/link/size/mtime/ctime·읽기 후 named leaf/부모 pin을 유지한다. **atime만 content pin에서 제외**한다. 파일·부모 교체/삭제/symlink·내용/metadata 경합·과대/부분 읽기는 계속 거절한다. original pidfd는 검증 후 닫으며 반환 JSON의 `original_native_lifetime_FDs_obtained=false`, authority false·host writes0을 유지한다. 이 snapshot은 다음 live owner/FD custody나 release 권위가 아니다.

실행 형태는 `이미 설치된 prefix/python/bin/python -I -B`의 승인된 helper/host 환경에서 검토한 script source와 JSON을 보호 stdin으로 전달하는 것이다. 이번 실제 검증은 script를 **메모리로 실행**했으며 host ELF/패키지 파일을 덮어쓰거나 새 native 실행 출처로 표시하지 않았다. source SHA를 전후 기록하고 마지막 strict JSON 보정 뒤 동일 고정 source로 실제 두 노드를 다시 검사했다.

## 시험과 실제 관측 수준

신규26 TEST는 완전 읽기/FD 종료·atime-only 허용·내용/metadata/교체/삭제/symlink 경합·부모 symlink·empty/과대/쓰기/setid/hardlink/owner/bool bound·잘못된 host 입력·빈/과대/비밀/중복-key CLI 실패의 안전 출력이다. 관련 FIRST live driver/template/route/CRI peer 회귀를 포함해 **5파일207 수집/실행/통과**, literal JUnit exact·failure/error/skip0·경고2·source1549 전후 동일이다. 이전 focused21/22·related203과 중간 full17,028은 최종 수에 합산하지 않는다. 전체589파일 **17,032 수집만/전수 실행0**이다. 새 /tmp fixture만 사용·PG 잔존0·보존35DB 접촉0이다. 정적 design/OpenAPI/CRI/ruff/format/target mypy/diff 검증을 별도 기록하며 전체 타입 검사 통과를 뜻하지 않는다.

실제 AMD/ARM 최종 collector2는 manifest·payload709·caller/PID1·current kubelet/socket을 수용했고, **같은 새 prefix의 `state/native-runc`가 두 노드 모두 없음**을 확인했다. 디렉터리를 만들거나 이미 닫힌 v569/v575 owner를 채택하지 않았다. 따라서 실제 fresh native 실행 수명 준비는 아직 미완료다. 원래 성공 ARM private reader와 실패 AMD reader를 새 결과로 덮어쓰지 않았다.

최초 final-current의 installed CLI는 이전 pilot token 만료로 종료했다. 원래 로그/exit1·private leaf finally 정리를 보존했고, 같은 승인된 issuer signing key/subject/audience/header에서 **로컬 토큰2만 새 jti/iat/exp로 발급**했다. issuer/provider·키/JWKS·API/Secret·RBAC는 변경0이다. 실제 current reader가 갱신 토큰의 현재 API 인가를 다시 검사한 뒤 성공했다. 이를 원래 실패나 자격의 자동 무기한 연장으로 표시하지 않는다.

최종 제품4/Secret/PVC/DB UID·Ready13 scope11/source8r2/current·원래595파일 SHA·node boot/helper·중앙 raw/session/fact/group/usage/settlement/ledger0·기존 Unknown hold180을 유지한다. API/worker image586/source25ea357·ARM observer588·host prefix/parent는 불변이다. reserve/prepare/route/start·LWS·NRI·GPU·host 쓰기/신호·SQL DML0이다. SQL001..062/lock63·원본11/frozen45/native70/서명·직전64증거/private12,342을 검증해 보존했다.

## 다음 필수 구현·실제 시험

같은 설치·Draft1·Ready13·source8r2·image/host/parent와 v595 권한을 재사용한다. 다음은 승인된 RW platform 범위 안에서 **현재 parent/boot/manifest pin을 대조한 빈 native-runc의 최초 준비2**와 fresh original manager/primary/kubelet/credential FD 수명·실패 원복을 **예약 전에** 연결하는 것이다. 기존 생성·부분/응답 유실은 자동 삭제/재생성/새 owner 채택하지 않으며 독립 읽기로 확인한다. root 존재/빈 상태를 NeverAllocated나 물리 반환으로 해석하지 않는다.

이어 수정된 operator admission→actual Submitted/scheduled member·node-observer-v2 publisher/observer Ready를 첫 Create/Start 전에 연결→실제 GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 반환/기존 비영 usage/release·원장/Credit 정산·다중 노드→same P2 사용자/자격/복구→P3 fault/backup/restore/RC/고정소스 전수 실행이다. 이미 완료한 권한/이미지/source/프로젝트 준비 반복·같은 승인 재질의·Unknown 우회0이다.
