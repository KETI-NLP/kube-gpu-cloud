# v0.598 — 실제 CNI 외부 회전의 공식 읽기 검증·source8 조합

기준 `0424a90` / schema062. [직전 root 수용](runtime-native-root-first-acceptance-v0597.md), [검증](../evidence/runtime-current-cni-projection-v0598-2026-10-12.json), [최신 상태](status.md). 같은 설치/host/root로 예약 전 입력을 실제 조합하다 드러난 필수 현재성 결함을 해결했다. 새 원본 FD live 수명·예약·LWS/NRI/GPU·정산은 아직 시작하지 않았고 첫 배포판 미완료·goal active다.

## 실제 입력과 거절 원인

현재 cluster/node UID·boot/helper·제품4 full spec/UID·API/DB/Secret을 재검사했다. 같은 source586/payload709 host의 official FIRST collector2는 root pin/empty·caller/원래 kubelet을 수용했다. GPU mapping/driver·각 인프라 process3·typed 원래 PID1 stream·kubelet config를 독립 읽고 close/namespace 원복했다. 현재 v1.35.5+rke2r2의 실제 MemoryQoS metric0·CPU/memory/swap/hugepage·DNS/mount·SELinux 부재 입력도 양 노드에서 수용했다. 종료한 helper의 FD를 미래 owner로 채택하지 않는다.

기존 current material/layout/source 조합은 AMD source4에서 성공했지만 ARM의 CNI credential 기대 SHA에서 거절됐다. 원래 실패/exit1을 보존했다. 이후 독립 읽기가 **외부에서 이미 회전된 credential의 내용 SHA만 다르고 원래 inode/mode/bytes·config/ELF·CA는 동일**함을 확인했다. 원래 daemonset/service/SA UID·현재 spec에서 principal/destination을 확정하고 **실제 native CA/TLS SSR**가 Canal principal을 인증했다. 단순 JWT decode나 SHA가 권위라고 판단하지 않았다. 이번에 CNI 자격을 변경/발급/복사하거나 파일을 덮어쓰지 않았다.

## 공식 수집기와 재사용 계약

`scripts/probe_runtime_cni_current.py`는 기존 `gpu-platform-original-canal-cni-inputs/v1`의 metadata shape를 유지하는 read-only operator 도구다. 원래 고정 config/credential/ELF paths·root/mode/single-link/bytes·bounded SHA·원래 dirfd/조상 symlink·inode/mtime/ctime를 대조한다. atime는 내용 pin에서 제외한다. config/ELF의 SHA 변경은 거절하며 credential의 SHA만 후속 실제 인증을 통과할 때 사본에 반영한다. 기존 history/manifest·입력 dict는 변경하지 않는다.

strict/bounded JSON·고정 native HTTPS Service IP:443·현재 Canal principal·credential의 server/CA/token 단일 값·exec/auth-provider/insecure/private-key 거절·JWT sub/expiry/bool 검사·원래 CA 파일 일치·native TLS SSR201/정확한 subject·64KiB 응답 한도·**redirect/resend 없음**·원래 연결 close를 유지한다. JWT metadata는 권위가 아니며 실제 TLS 인증이 필수다. 인증 후 모든 원래 파일/CA/boot를 다시 읽어 경합·회전을 거절한다. credential 원문·Bearer·키/CA 원문은 출력·저장하지 않고 metadata만 반환한다. source/epoch/등록·권한·accounting/실행 flag를 만들지 않는다.

같은 installed host interpreter/helper에 검토한 최종 script를 **메모리로** 전달해 실제 AMD/ARM에서 인증했다. AMD SHA unchanged·ARM SHA changed다. host package/ELF/권한/daemon·CNI 실행 변경0이다. 기존 source 조합기는 이 결과의 config/ELF/credential identity/bytes 전체를 원래 선언과 대조하고 credential SHA 한 필드만 명시적으로 연결했다. 이후 **실제 source4×2 revision2/current/빈 raw0/ACK0/session0·layout29/CNI·원래 archive/key/link** 조합이 양 노드에서 통과했다. FIRST/CAS/새 epoch·과거 원문 backfill/authority 생성0이다.

## 로컬 실패·경쟁·시험 결과

신규35 TEST는 unchanged/changed credential의 TLS 필수·SHA 한 필드만 변환/입력 불변/비밀 미출력, config/ELF/identity/mode/bytes/bool/path/boot/principal/endpoint/CA drift·plugins/중복 token/private key, TLS 거절·인증 뒤 credential/CA/boot/config 경합·symlink·redirect/403/subject/과대/잘못된/중복 JSON/응답 유실의 연결 종료·bool/expired claim 거절을 다룬다. transport positive는 TEST fixture이며 실제 인증 증거와 구분한다.

최초 focused26은23pass/3fail였다. fixture의 `bin.mkdir()`가 현재 umask에서0775가 되어 기존 조상 경로 거절이 올바르게 발생했고, fixture를 명시0700으로 보정했다. 최초 related315는313pass/2fail로 종료했다. 잘못된/중복 JSON의 기존 **ProtocolError**를 TEST가 ValueError로만 기대한 문제였으며 예외 기대만 맞추고 서버/decoder/인가를 완화하지 않았다. unused import/target mypy의 None 흐름도 보정했고 원래 실패·예비 focused26은 최종에 합산하지 않는다.

최종 동일 source1553의 관련8파일 **315 수집/실행/통과**, literal JUnit exact·failure/error/skip0·경고2·신규35다. 전체591파일 **17,087 수집만/전수 실행0**·새 /tmp fixture/PG 잔존0·보존35DB 접촉0이다. 정적 design/OpenAPI/CRI/ruff/format/target mypy/diff를 별도 기록하며 전체 타입 검사를 뜻하지 않는다.

최종 same-install API 인가·native DB TLS READ ONLY는 제품4/Secret/PVC/DB UID·Ready13/source8r2/current/원래595파일 SHA·Unknown hold180·중앙 raw/session/fact/group/usage/settlement/ledger0을 유지한다. API/worker image586/source25ea357·ARM588·host/root/원문/키/issuer는 그대로다. token 재발급·Cluster writes·host 쓰기/신호·reserve/prepare/route/start·사용자 LWS/NRI/GPU·SQL DML0이다. SQL/lock63·원본11/frozen45/native70/서명·직전66증거/private12,536을 검증해 보존했다.

## 다음 필수 구현·실제 시험

같은 root/이미지/source/권한을 다시 만들지 않고 **이번 현재 입력과 인증된 CNI SHA projection을 연결한 fresh original manager/primary/kubelet/credential FD 수명·실패 원복을 예약 전에 구성**한다. stale CNI 선언이나 닫힌 actor/FD를 owner로 채택하지 않는다. 이어 같은 Draft의 수정 operator admission→actual scheduled member·node-observer-v2 publisher/observer Ready를 첫 Create/Start 전에 연결→GPU/raw/headACK·응답 유실/재전송/재시작/current·독립 반환/기존 비영 정산·다중 노드→same P2 사용자/자격/복구→P3 fault/backup/restore/RC/고정소스 전수 실행이다. snapshot/빈 ACK·TLS 인증·서명만으로 allocation/fence/물리 반환을 주장하지 않고 같은 승인 재질의·Unknown/SQL 우회0이다.
