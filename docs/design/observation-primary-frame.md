# 원래 관측 TLS의 listener 전 상호 검증

2026-10-25 · v0.829 후속 / schema064 · 기준 `80c5f3a7`.
[검증](../evidence/observation-tls-preflight-2026-10-25.json).

## 발견한 실패와 보정

기존 private 입력은 canonical hex/DER pin을 검사하고 sealed FD로 키와 인증서를
SSLContext에 읽었다. 그러나 `load_cert_chain` 성공은 상대방의 CA 신뢰·유효 기간·용도·
hostname 검증 성공을 뜻하지 않는다. 실제 listener를 만들기 전까지 잘못된 hostname,
다른 CA, 만료 controller, 서버/클라이언트 용도 교체 두 경우를 거절하지 못했다.
새 로컬 재현5개가 모두 listener 생성 지점에서 실패했다. 실제 cluster에서 이 결함이
과거 Unknown이나 장애를 일으켰다고 소급 확정하지 않는다.

`bind_original_observation`은 기존 `_context`가 만든 같은 server/client context로
`observation_tls_preflight`를 수행한 뒤에만 고정 loopback listener를 만든다.
OpenSSL TLS1.3 MemoryBIO 양쪽의 handshake를 모두 완료하므로 클라이언트 쪽 handshake
종료만 보고 뒤늦은 서버의 client-certificate 거절을 놓치지 않는다. 같은 CA 신뢰/용도/
유효 기간/hostname 정책과 양쪽 정확한 DER pin을 검사한다. 새 CA 형식·인증서 수명·
provider 조건이나 자격 발급 절차를 만들지 않는다.

이 검사는 socket·network·FD·thread·application 요청을 만들지 않는다. 메모리 교환이
진행되지 않으면 거절하고 기다림/재시도/자동 원복을 하지 않는다. 원래 current를 시작·
진행 중·마지막에 재검사하며 성공 receipt나 권한 cache를 저장하지 않는다. 실제 요청의
mTLS/현재 중앙 위임과 native/physical 검사는 그대로 필요하다. TLS의 미래 만료나
기동 뒤 권한 상실을 사전 성공으로 면제하지 않는다.

기존 순서에서 compatibility probe·S1 bootstrap journal·route 효과보다 앞이며,
root frame의 앞선 환경 진입까지 없다는 뜻은 아니다. 잘못된 입력으로 생긴 private
stage5개는 기존 경계대로 보존하고 자기 stack의 FD만 닫는다. 검사 실패가 자격 삭제,
Unknown/Credit/slot 해제나 GPU 물리 반환 권한은 아니다.

## 실제 실행한 시험과 범위

코드를 고정한 같은4344파일 snapshot에서 **14개 전체 파일 377수집/377실행/377통과**, 신규15·
1131개 setup/call/teardown 통과·원래 pytest2개 exit0이다. focus127의 pytest 시간230.71초/
부모232.5008초, regression250의 pytest210.48초/부모212.3713초를 구분해 보존했다.
경고는 각각2/4건이다. 전체 프로젝트 수집·전수는0이다.

신규15는 위5개 거절, 네트워크/FD 없는 양성, 두 DER pin, 전/중/후 current 상실,
양쪽 TLS 정책 약화 거절, 같은 context의 동시32쌍, 새 interpreter3회의 양성→만료 거절→
양성 재검사를 포함한다. 동시 pair나 child 수를 pytest 통과 수에 추가하지 않는다.
원래 frame/pipe/startup/custody/access·Node reference·Planned Raw·응답 유실/replay·
S1/API ACK·관측 수락/정리 회귀도 실행했다. 양성 root/host/GPU/native/exit 권한 포트는
TEST이며 **실제 root frame 기동·source·GPU 수용은 아니다**.

수정 전5실패, 보정 예비5통과, 확장 예비15통과는 최종377에 가산하지 않는다.
초기 Ruff의 fixture F811 두 건과 format 필요1파일은 대화 출력으로 확인·보정했으며
별도 파일에 봉인했다고 주장하지 않는다. 최종 Ruff check/format·mypy·diff는 통과했다.
새/tmpPG2개는 종료·잔여 postmaster.pid0이다. 감사49참조·원래 collection/phase/JUnit/
PID/birth/exit/source SHA와 이전 실제909 감사의 참조를 대조했다. `/tmp` 보존을
영구 backup/RPO 수용으로 표시하지 않는다.

제품 package/native bytes 변경은0이며 embedded installer script1개·TEST1파일을
보정했다. 기존 실제909 prefix/capsule·중앙 image는 수정하거나 재설치하지 않았다.
이번 실제 cluster/host/GPU/source/DB/설치/전환은0이다. SQL001..064·uv.lock·원본11·
동결45·보존35DB 및 역사 Raw/Gap/Unknown/Credit/slot을 유지한다.

## 다음 필수 개발·시험

P1-O3/R2: 실제 같은 primary/daemon/첫 Node/user/source/S1의 Raw/archive/headACK·
유실/재전송/재시작/current를 수용한다. exact580의 완전 allocation/backing/공유·위임/
지연/firmware·독립 end/fence의 적격 physical backend는 여전히 미수용이다. 이번 TLS
검사나 관측 ACK·종료를 실제 실행 권한/반환/정산으로 승격하지 않는다. 완료909 설치/
actual64/CAS·ALL/reset 재시도·oldGap/Unknown 우회도 하지 않는다.

기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드→동일P2 공식 offline/TLS/분리DB/API·CLI·
worker/복구 여정→고정P3/RC·최종 전체 회귀는 필수 잔여이며 **첫 배포판 미완료**다.

# 기존 구현 이력 — 원래 primary 설치 프레임의 관측 입력·명령 연결

2026-10-25 · v0.829 후속 / schema064 · 기준 `d3688542`.
[검증](../evidence/observation-primary-frame-2026-10-25.json) · [직전 FD handoff](observation-installer-handoff.md).

## 구현한 계약과 수명

기존 `runtime_original_installer_startup.packet`의 비공개 두 줄 입력에 선택적인
`observation_tls`를 추가했다. profile은 `gpu-platform-original-installer-observation-tls/v1`이며
CA 공개 인증서·server/controller 인증서와 키의 canonical hex, 정확한 server/peer DER SHA,
hostname, workers만 받는다. 추가 필드·상한 초과·비정규 hex·잘못된 DER pin·bool worker를
거절한다. 키 발급·CA 개인 키·자동 provider·새 source·기본 위임은 추가하지 않았다.
이 입력이 없으면 새 관측 파일이나 listener를 만들지 않는다. caller가 별도로 넣은
`observation_control`/숫자 FD를 채택하는 우회도 거절한다.

실제 embedded primary `_main`은 원래 actor/primary/kubelet/manager/권한 검사를 거친 뒤,
기존 root 소유 tmpfs stage의 held dirfd/O_EXCL/0600/fsync writer로 고정 TLS leaf 5개를
기록한다. 파일 해시를 기존 `_Custody`로 보존하고 기존 sealed memfd TLS loader를
server/client 양쪽에 재사용한다. 키와 인증서 불일치는 socket 생성 전에 거절한다.
준비한 값은 기존 probe/first-bootstrap journal/route 작업 전에 execution에 결속한다.
공개 originals에는 경로·해시·FD metadata만 있고 인증서/키 hex는 넣지 않는다.

새 listener는 **선택 입력이 있을 때 IPv4 `127.0.0.1`의 임시 포트 하나**에만 bind/listen한다.
외부 interface/port 입력은 없다. backlog8·기존 workers1..32를 사용한다. 다른 로컬 프로세스가
접속하더라도 TLS1.3 mTLS, 정확한 peer DER, 기존 중앙 current 위임을 통과해야 한다.
이는 host bind의 구현 범위이지 실제 host 설치 승인/수용 증거가 아니다. 실제 실행 전에는
현재 대상/namespace/boot/권한과 loopback 영향 범위를 기존 승인에 대조한다.

원래 `ExitStack`이 socket·관측 duplicate·TLS 보존을 소유하고 직전 구현의 gated child
handoff/첫 Node 수락기로 전달한다. 알려진 정상 close 뒤 기존 stage cleanup이 자기 pin을
대조해 TLS leaf도 정리한다. 부분 실패에서 소유 FD는 닫되 비공개 partial 파일을 임의 삭제하지
않는다. 활성화 뒤 불확실한 EOF는 기존 `_retain_uncertain_originals`로 보존한다. listener
close/accepted drain/child 종료는 GPU 물리 반환이나 Unknown 해제 권위가 아니다.

## 같은 원래 pipe의 두 명령

`OriginalInstallerPort.observation(request)`는 기존 stdin/stdout을 빌려
`rm-history-finish-exited`, `observation-flush`만 전달한다. target/custody와 기존 request
형식·1024바이트 상한을 검사하고 canonical 요청 bytes를 I/O 전에 보존한다. 다른 native/
allocation/fence 명령, 경로·source·키 선택은 허용하지 않는다.

primary frame은 같은 original driver가 시작을 시도했고 manager child가 여전히 live인지
확인한다. native 권한 정책, custody, cgroup view, private manager, primary, 현재 manager
자원과 관측 transport를 요청 전후 다시 확인한다. 활성화 전의 옛 kubelet이나 NewAdmission
조건을 다시 요구하지 않는다. 실제 첫 Node의 기존 mTLS/current 인가는 그대로 별도 수행한다.

응답은 원래 요청 SHA와 기존 count/result 및 false 권위 flags로 결속한다. timeout은 동일
pending 응답과 buffer를 유지하며 자동 재전송하지 않는다. 잘못된 hash/target/권위 flag는
transport를 거절 상태로 두고 재동기화하지 않는다. 확인된 응답 뒤의 명시 재요청은 기존
journal/outbox 멱등 경로를 사용한다. ACK 후 current 유실은 성공 응답을 거절하되 이미
저장된 Raw/ACK를 되돌리거나 Unknown/Credit/slot을 해제하지 않는다.

## 실제 실행한 검증과 한계

최종 같은 **4334 source SHA**, 관련 **12개 전체 파일 319수집/319실행/319통과(신규34)**,
957phase·원래 pytest2개 exit0이다. focus69와 regression250의 부모 wall 시간은 각각
37.1764초/227.3043초이며 pytest 자체 시간과 분리해 JSON/원본 log에 보존했다. 경고는
각각2/4건이다. 전체 프로젝트 수집/전수 실행은0이다.

신규26은 closed TLS 입력·선택 없음·caller FD 채택 거절·키 불일치·필수 mode41 정책·
write 전/후·retain 뒤 current 유실과 FD 복귀·실제 로컬 TLS/동일 Node/S1/API/ACK·ACK 후
권한 유실·금지 명령을 확인한다. port 신규8은 요청 결속·명시 재요청·잘못된 응답3종·
금지 명령3종·timeout 동안 caller dict가 바뀌어도 같은 pending 참조 보존을 검증했다.
기존 custody/startup/capture/native access/lifetime/handoff/service/control 회귀를 포함한다.

**완전한 root primary `_main`이나 실제 pilot/GPU 성공 시험은 아니다.** 긍정 host/root/
kernel/GPU/controller 인가 포트는 TEST이며 로컬 loopback/TLS/Node/S1/API만 실제다.
새/tmpPG2개는 종료·잔여 postmaster.pid0이다. 실제 cluster 읽기/exec/source/DB/host listener
설치/rollout은0이며 기존907 배포본에 이번 코드를 설치하지 않았다.

예비65통과와 중간 focus69통과/regression249통과·정적1실패를 별도 보존했다. 기존 AST
시험이 native 권한 review 호출을2곳으로 가정했지만 새 관측 경로에서3곳이 된 실패다.
세 곳의 같은 정책과 관측의 live-manager/current callback을 검사하도록 보정했으며,
앞선 결과는 최종319에 가산하지 않았다. Ruff check/format7파일·제품4 mypy·diff 검사를
통과했다. 감사52참조·원래 collection/phase/JUnit/exit/SHA를 보존하고 SQL001..064·uv.lock·
원본11·동결45를 대조했다. 보존35DB 접근과 역사 Raw/Gap/Unknown/Credit/slot 변경은0이다.

## 다음 필수 개발·시험

P1-O3/R2: 갱신한 공식 설치물과 현재 승인 범위를 확인한 뒤 같은 실제 primary/daemon/
첫 Node/user/source/S1에서 명시 종료 Raw→archive/headACK·응답 유실/재전송·재시작/current를
fresh actual로 수용한다. 적격 exact580의 완전 allocation/backing/공유·위임/지연/firmware·
독립 end/fence composite는 여전히 미수용이며 Exited/진단/free-return/ACK로 대체하지 않는다.
새 source로 과거 Gap을 소급 증명하거나 완료 actual64/공급/반입/CAS·ALL/reset을 반복하지 않는다.

기존 중앙 실제 비영GPU/LWS 정산·지원 다중노드 학습/추론→동일P2 공식 offline/TLS/분리
DB 역할·API/CLI/worker 여정/복구→고정P3/RC·최종 전체 회귀는 필수 잔여다. 선택 UI나 부가
기능으로 범위를 늘리지 않으며 **첫 팀 배포판은 미완료**다.
