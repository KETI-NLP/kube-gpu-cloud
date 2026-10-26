# 같은 64-link의 자기 공유 할당 단회 원문 수집

## 현재 후속 — 실제 frame bytes의 격리 중앙 전달·복구 대조

2026-10-26 · 기준 `fc76984f` · [검증](../evidence/client-storage-content-central-2026-10-26.json).

아래 실제 응답732633byte/41frame·361104byte의 SHA/bytes를 유지한 채 기존 S1 `retain`/
publisher/chunk/outbox/API/PG/archive 경로에 실제 내용을 전달했다. **S1의 생산자·root/kernel/
native 권한 포트·원래 owner·등록 신원은 TEST**이고 새 `/tmp` PG/API만 사용했다. TEST journal의
source와 실제 원문 scope가 다름을 명시 검사했으며 원래 capture scope를 재작성하거나 이 로컬
서명을 실제 source 인증·소급 S1/Gap 증명으로 표시하지 않는다. 이 시험은 실제 설치/primary
기동·사용자 LWS 실행 수용이 아니며 첫 배포판의 별도 새 gate도 아니다.

기존 mode41 S1은 frame을 base64로 encode한다. 최초 외부 TEST는 hex 응답과 곧바로 비교해
1수집/1실행/0통과/1실패(exit1)했다. 제품 wire를 바꾸지 않고 원래 `decode_frames`로 비교했다.
초기 source/log/3phase/exit를 보존했다. 초기 assertion diff에는 counter header의 encoding 차이가
표시됐고, 후속 검사는 generic check로 바꿔 실패해도 private frame/원문 비교값을 출력하지 않는다.

최종 같은4358 repo SHA의 외부 임시 TEST1파일 **1수집/1실행/1통과**·3phase·exit0·경고2·
pytest21.58초/부모22.464162409초다. 실제 bytes를 포함한68 batch의 원래 중앙 COMMIT 직후
중간 응답1회 유실을 주입하고 기존 키 없는 outbox 재개로68 ACK를 확인했다. 전 batch의 명시적
archive verify/export가68개 모두 원래 envelope와 일치했고 ACK 뒤 재upload0·내용 재표본0이다.
원래 TEST S1 bundle/outbox bytes와 비영 Credit hold·원장/예약/quota를 불변 대조했다.
과거601이나 초기 실패를 최종 통과 수에 가산하지 않았고 전체 프로젝트 수집/전수는0이다.

새/tmpPG는 초기/최종2개 모두 종료·그 임시 범위의 postmaster.pid 잔여0이다. 보존35DB 접근0·
SQL001..064/uv.lock/원본11/동결45·실제/옛 거절 원문 보존이다. 저장소 제품/scripts/TEST 변경0·
실제 cluster/host/GPU/source/제품DB 변경0다. 감사28참조 SHA256
`0f656942797d9bfa1202d3c358d898d379255b10c10ab14ac3dec3ae1278c4cc`다.

다음 P1-O3/R2는 실제 원래 primary/daemon/첫 Node/user/source/S1의 현재 신원/위임으로
해시 조회→종료 Raw→archive/headACK·유실/재전송/재시작/current를 수용하는 일이다.
적격 전체 backing/위임·지연/firmware·독립 end/fence·기존 중앙 비영GPU/LWS 정산·지원 다중노드→
동일P2/P3/RC·최종전수는 여전히 남는다. 같은 자기 진단/설치 반복이나 TEST 신원/서명으로
대체하지 않고 물리/S1/회계false·첫 배포판 미완료를 유지한다.

## 실제 수용 이력 — 원래 실행 자식의 활성64·내구 원문 해석

2026-10-26 · 기준 `47d4e809` · [검증](../evidence/client-storage-observed-child-actual-2026-10-26.json) · [실제 새 설치](observation-control-arm-inactive-install.md).

기존 승인된 같은64/최대45초 admission·고정 Root2/16KiB sysmem/duplicate/Free 범위에서 Spark의
원래 post-arm 자식1회를 실행했다. 새711233 prefix의 전체909/artifact45·fresh exec 함수 import를
독립 재개방까지 확인했으므로 부모 메모리 overlay가 새 exec에 존재한다고 가정하지 않았다.
고정 public packet133422byte·기존 launcher/main adapter는 embedded CHILD 문자열을 그대로 보존한다.
현재 subject/exec 권한·namespace/node/helper UID/boot·완료parent/Secret/중앙5·이전39 manifest를
전후 검사했다. 새 source/키/DB/Unknown/Credit/slot·driver/서비스/노드 설정 변경0이다.

실제 원격exit0·19.267240668초·64link의 두 miss counter0·실패목록0·capture close/원래 FD 복귀다.
parent current RPC·원래 pidfd/Popen·관측된 task/native held boundary·원래 자식 exit/회수 뒤 seal/read를
기존 코드 그대로 사용했다. 원래 실행 시도1회이며 관측 timeout을 재실행 권한으로 사용하지 않았다.
원격 stderr0·stdout732633byte SHA256
`beab084a48676175d75d1d11debd591cf0aed3e1a82af6f6cae2fa2659c575d5`를 개발 host
0700 `/tmp/gp-observed-child-active.Uq5YIezG`의0600 원문으로 파일·디렉터리 fsync/재읽기했다.
기존 exclusive intake의 별도0600 원문과 전체 bytes 일치 후에만 strict JSON/기존 decoder를 실행했다.
원문·native 식별자/주소/자격은 출력·커밋하지 않았다.

기존41frame/361104byte SHA256
`b9c0c8ab5ad4bc9c3239bd5f459ecf87f8cdcae8897be81bf6d5eaa54b651b6c`가 수용됐다.
같은 원문의 관측 native 호출13/task1·Root/storage2·storage Free 진입/반환2·미관측 Root0이다.
Root와 storage는 한 decoder의 원래 객체로 연결했고 이전 거절 원문은 수정/재해석하지 않았다.
**typed firmware 응답 Root0·미인증 source/producer custody·RM reference/firmware·독립 backing end/fence
미해결**이다. storage Free 반환은 native reference retirement/firmware 응답/전체 FD·VMA·backing 종료가
아니다. synthetic scope UUID는 실제 등록된 source/user가 아니며 source/S1/물리/회계 권위false다.
진단은 실제 학습/추론·사용자 LWS·중앙 정산 또는 적격 전체 backend의 수용이 아니다.

같은4357 repo SHA에서 설치 관련6전체파일311/311/311과 활성 관련8전체파일290/290/290을
수집/실행/통과했다. 중복 없는14파일601·1803phase·각exit0·경고 각2이며 전수는0이다.
자식/실패/권한 상실/FD 교체/모호한 종료/프로토콜·동시8/cold2는 기존 사례 안의 시험이다.
양성 GPU/root/cgroup/boundary fixture와 위 실제 원문은 별도 증거다. 설치395명령 중394 exit0/
초기 재개방1 exit1, 활성90/90 exit0는 pytest 수와 합산하지 않는다. 감사636참조 SHA256
`d8970b2a22e082805fcd68471d00e1ff264bc07535faf1d789f99bb47fba89e0`다.
제품/scripts/TEST 변경0·새PG/보존35DB 접근0·SQL001..064/uv.lock/원본11/동결45 유지다.

다음 P1-O3/R2는 같은 자기 진단/설치 반복이 아니라 실제 원래 user/source/S1의 Raw/archive/headACK·
유실/재전송/재시작/current와 적격 전체 backing/위임·지연/firmware·독립 end/fence의 수용이다.
기존 중앙 usage/release·원장/Credit 실제 비영GPU/LWS·지원 다중노드→동일P2 설치/사용자 여정·복구→
P3/RC·최종전수는 남는다. 선택 센서/gate·ALL/reset·Unknown 우회로 대체하지 않으며 첫 배포판 미완료다.

## 이력 — 기존 initial-wake 계약에 맞춘 원래 실행 자식

2026-10-26 · 기준 `fd2d64dd` · [검증](../evidence/client-storage-observed-child-2026-10-26.json).

직전 실제 원문의 native/task/storage0을 정상 음성으로 처리하지 않고 실행 구성을 수정했다.
같은 `_ClientStorageCapture`64 arm 이후 고정 새 Python 자식 하나를 시작한다. 기존 initial-wake가
실제로 관측하는 자식 출생을 사용하며 관측자 행 삽입·PID 사후 발견/채택·새 hook/mode는 없다.
자식은 같은 Root2/16KiB sysmem/duplicate/Free·FD close만 수행한다. 기존 `_workload` 본문을
`runtime_rm_shared_probe._fixed_workload`로 이동했고 이름/qualifier/docstring을 제외한 AST 동일성을
검사했다. 기존 shared 모듈의 나머지 AST와 부모 `_guard`도 그대로다. GPU 계산·mmap/VA·reset은 없다.

### 원래 자식·권한·종료 계약

부모가 같은 관측자의 PID/TID·boot/cgroup/현재 권한·45초 admission deadline을 보유한다.
자식은 고정 `sys.executable -I -B -u -c CHILD`이며 외부 source/provider/command 입력을 받지 않는다.
`close_fds=True`와 자기 SeqPacket FD 하나만 전달해 부모의 BPF/GPU/자격 FD를 상속하지 않는다.
환경도 loader/Python 자격·경로 변수가 없는 기존 제한 항목만 사용한다.

부모는 spawn한 Popen의 PID가 살아 있을 때 원래 pidfd를 열고 fdinfo PID·device/inode/mode를 결속한다.
타인 pidfd·FD 교체·중복/불리언 순번·noncanonical/중복 key·추가 key·초과 크기/ancillary truncation은
거절한다. 자식의 순번 있는 current 요청마다 부모의 같은 권한을 다시 확인하고 ACK하며,
자식도 자기 PID/TID/부모·정확한 boot/driver/compiled/loaded profile·cgroup 신원을 검사한다.
응답/완료를 cached permission이나 source/fence로 쓰지 않는다.

자기 workload 정리가 끝난 자식을 private channel에서 보유한 채 기존 `capture.boundary(init_pid=...)`를
호출한다. 전달 PID는 입력값이 아니라 그 Popen의 원래 PID이며 같은 pidfd를 계속 보유한다.
실제 관측된 origin task/start 세대·해당 worker·비영 native 호출이 없으면 release하지 않는다.
기존 boundary/current·살아 있는 자식을 재확인한 후 정상 exit를 요청한다. 완료 메시지/EOF만으로
성공하지 않고 원래 Popen exit0/회수와 원래 pidfd의 양성 종료를 확인한 뒤에만 seal/read한다.
이 종료도 GPU/firmware/전체 backing의 반환 증거는 아니다.

권한 상실·deadline·메시지/자식 오류 시 채널을 먼저 닫아 자식의 `finally`가 원래 Free/FD 의무를
수행하게 한다. 정리는 새 인가나 성공한 ACK를 요구하지 않는다. EOF 뒤 wait, 필요할 때 원래 pidfd의
신원을 신호 직전에 검사해 TERM/KILL·회수한다. pidfd 생성/결속 실패의 경우에도 원래 미회수 Popen만
사용하며 FD 교체를 새 대상/권위로 채택하지 않는다. timeout이나 kill 요청을 종료 성공으로 간주하지
않고 정리 실패는 실패로 남긴다. 다른 PID/원래 자식을 새 프로세스에서 복원하거나 재실행하지 않는다.

기존 Raw report/41 frame/mode·단회 arm/seal/read·coverage/FD 정리와 내구 보존 이후 해석은 그대로다.
새 source/journal·키/epoch·원장/Credit 경로는 없고 모든 physical/S1/accounting flag는 false다.
직전 실제 원문/거절을 새 코드로 고치거나 성공으로 재서명하지 않는다.

### 실제 로컬 시험과 배포 상태

고정4355 source에서 **관련8전체파일 290수집/290실행/290통과(신규40)**·870phase·exit0·경고2·
pytest134.39초다. 실제 로컬 CPU exec/socket/pidfd·부모의 inheritable sentinel FD 비상속·
held boundary 중 생존·양성 종료/회수·수집 호출의 arm→자식→boundary→exit→seal/read 순서를 검사했다.
권한 상실 전/중·원래 task/native 누락·잘못된 worker/pidfd·FD 교체·추가 응답/비영 종료·512 순번 상한·
메시지 손상·deadline/정리 실패와 새 프로세스2회·동시8개를 포함한다. 동시/cold 검사는 사례 내부이며
시험 수에 가산하지 않는다. **GPU/root/cgroup/관측 boundary 양성은 TEST**이고 실제 BPF/GPU 수용은0이다.

최초2파일50수집/실행의49통과/1실패는 TEST cgroup 경로/level/줄바꿈 구성이 맞지 않아 정상 자식도
초기에 거절된 오류다. 그때의 소스와 결과를 보존했다. 가짜 경로를 실제 fixture scope에 맞추고 모든
실패 사례가 의도한 단계까지 도달하는지도 검사했다. 이후 중간21/29/38통과를 보존하고 최종 코드를
고정해 전체8파일을 다시 실행했다. 초기/중간/과거 통과는 최종290에 합산하지 않는다.

제품2파일/TEST2파일 변경·ruff/format4파일·mypy2파일·문서/diff 검사다. 감사47참조는
`/tmp/gp-active-child-audit.0ynqfXUr/audit-result.json`, SHA256
`065953fcee8707941fc726777c3afec962a4fd8b2d907c2a61b20ac4e8917ee0`이다.
collection/phase/JUnit/원래 PID/birth/exit·전후 source·초기/중간 결과·이전 실제 감사94참조를 결속한다.
전체 프로젝트 수집/전수0·새PG0·보존35DB 접근/시작/migrate/신호0이다.
SQL001..064/uv.lock·원본11·동결45와 직전 실제 원문을 대조·보존했다.

이번 실제 cluster/host/GPU/BPF/source/DB·설치/중앙 전환은0이다. payload 파일 수는909이며 현재 SHA는
`711233cb5d9fb48061377ed9e96f5e18f1a2976a3e1d55c5d8920de9bb81181f`다. 직전 ARM909 manifest와
다른 agent 파일은 `rm_outer_close_decode`/`rm_root_free_decode`/`runtime_rm_shared_probe` 세 개다.
이는 로컬 manifest 비교이지 현재 호스트를 새로 읽거나 설치한 결과가 아니다. 새 shared 함수는 옛909에
없고 새 exec는 부모 overlay를 상속하지 않는다. 따라서 옛 prefix나 부모-only overlay를 그대로 써도
된다고 가정하지 않으며 새 capsule 생성/설치 완료를 주장하지 않는다.

**다음 P1-O3/R2:** 같은 소스의 공식 offline 설치물 갱신·CPU/내용 검증→기존 설치 보존/현재 대상·권한·
영향 대조→원래 자식의 실제 Raw 내구 보존/기존 의미 해석 수용이다. 선택 진단을 새 필수 gate로 올리지
않고 적격 전체 allocation/backing/위임·FD/VMA/지연/firmware·독립 end/fence와 실제 user/source/S1
Raw/archive/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드를 수용한다.
이어 동일P2 공식 offline/TLS/분리DB·API/CLI/worker 여정/복구→P3/RC·최종전수를 완료한다.
Unknown 우회·ALL/reset 반복 없이 **첫 배포판 미완료**다.

## 이전 실제 시험 — 승인된 활성64 단회·원문 보존 / 의미 해석 미수용

2026-10-26 · 기준 `8212840f` · [검증](../evidence/client-storage-active-actual-2026-10-26.json).

최신 사용자가 활성 수집/자기 할당 범위를 명시 승인했다. 같은 고정 CA/endpoint·원래 kubeconfig FD·
subject/exec 권한·namespace/node/helper UID·boot/Ready·설치909/파일45·root stat/manifest를
대조한 뒤 Spark에서 단회 실행했다. 자기 Root2/16KiB sysmem/duplicate/Free·FD close의 고정 경로이며
GPU 계산·mmap/reset·서비스/노드 설정·source/제품DB/Unknown/Credit/slot 변경은 없다.
기존 prefix/manifest/원문은 보존했고 새 설치/추가 hook/다른 실행·하드웨어 재시도는0이다.

전송 전 local 검토에서 준비물의 최상위 실행 코드와 기존 launcher의 `main()` 호출 계약 불일치를 발견했다.
원래 host source를 같은 global namespace에서 정확히 한 번 실행하는 main adapter만 보정했다.
host source/packet 두 번째 줄/두 제품 해석기 overlay/launcher는 그대로다. 원래130,678바이트/SHA와
준비 당시 승인false/시도0 기록은 수정하지 않았다. 실제 전송은 **131,295바이트**,
SHA256 `a06b491fe098a5c3872b22b4217ad516eb23954f762911ae530d5544aff45038`의 별도 기록이다.
로컬 안전 stub으로 기존 오류를 재현하고 adapter의 단회 실행/global 의미·두 번째 입력 소비·
실제 host source의 개발 prefix 거절을 검증했다. 양성 host/BPF 포트 시험으로 보고하지 않는다.

### 실제 결과와 해석 경계

원격 실행은 **1회/exit0/19.208초**, stderr0이었다. arm/sample 시도·64 link/miss0,
capture close 성공·원래 descriptor 집합 복귀·실행 전후 설치물/신원 일치를 확인했다.
전체 응답 **732,632바이트**를 원격 stdout에서 개발 host0700 디렉터리/0600 파일로 직접 기록하고,
원래 terminal 뒤 파일·디렉터리 fsync·기존 exclusive intake의 재읽기 바이트 대조 뒤에만 해석했다.
응답 SHA256은 `12d4ef33dfec12f6c28465bbafe3a8adfeaaacf967df2d494ec63cd6942bc914`다.
41 frame의 합은361,104바이트다. Raw는 `/tmp/gp-active64-actual.neiGBLY4/` 안에만 보존했고
자격·관측 원문·kernel 주소를 문서/커밋으로 내보내지 않았다. `/tmp`는 영구 backup 수용이 아니다.

`raw_window_collected=True`/내구 인수 성공이지만 **`decoded=False`/DiagnosticError**다.
기존 decoder는 system-pages header error1을 `rm_native_graph_decode`에서 거절했다.
기존 순수 page-guard 재생은 이를 create-entry **`unclassified_guard`1**로 계수한다.
contiguous/import/SGT error0·DMA의 한 create/free 관측도 전체 chain을 수용하게 하지 않는다.
native 호출0·initial-wake task0·storage birth/entry/return/clock 모두0이다.
이 0들은 실제 자기 자원의 부재나 물리 반환을 뜻하지 않는다. Raw를 고치거나 부분 inventory로
교체·재서명하지 않았으며 실제 등록 source/S1/physical/accounting 권위는 모두false다.

### 확인한 구성 결함과 남은 원인 구분

고정 workload는 arm 이전부터 실행 중인 **관측자 자신**에서 호출됐다. 반면 기존 `_InitialWakeTrace`
및 `rm_dispatch_windows.current_task`는 arm 뒤 실제 initial-wake로 관측한 task/start 세대만 선택하고
관측자를 새 사용자/task 행으로 채택하지 않는다. 따라서 이 workload 배치는 자기 Root를 기존 원래
실행 자식의 관측으로 만들 수 없다. 원문 native/task0과 코드의 선택 계약이 이 불일치를 뒷받침한다.
이는 드라이버/하드웨어/권한 실패라고 판정한 결과가 아니며, **진단 실행 구성의 결함**이다.
다만 이 v2 generic guard1이 정확히 어느 내부 분기에서 발생했는지는 원문만으로 확정하지 않는다.
실패한 native/task 결속을 fallback/사후 채택·부분 관측 무시로 수용하지 않는다.

다음 수정은 기존 원래 실행 자식의 initial-wake·current·보유 종료/실패 정리 계약과 고정 workload를
연결하고 로컬 실패/경쟁/재시작을 검증하는 것이다. 단순 재실행·관측자 행 삽입·PID 번호 재검색·
새 센서/계정/권한 조건으로 해결하지 않는다. 이 운영자 진단은 적격 전체 backend 대신 요구되는
새 release gate가 아니다. [첫 배포판 필수 경로](first-release-critical-path.md)를 유지한다.

### 실제 시험·회귀·감사

실제 실행 전 고정4353 repo SHA의 외부 임시2파일 **39수집/39실행/39통과**·117phase·exit0다.
최초39의38통과/1실패는 동적 compile traceback에 source text를 기대한 TEST 오류였다.
원래 prefix guard의 AST line을 대조하도록 보정했고 원본/결과를 보존·최종 가산0이다.

이후 같은 원문의 error 형태를 **합성** fixture로 회귀하는 TEST6개를 기존 decoder TEST에 추가했다.
진단표가 error와 일치해도 chain 거절 유지·counter 불일치의 더 앞선 거절·Raw 불변/권위false를 검사한다.
실제 원문은 fixture에 복사하지 않았다. 관련6전체파일 **229수집/229실행/229통과(신규6)**·687phase·
exit0·경고2·pytest109.82초다. 최초229의227통과/2실패는 TEST가 실제 더 앞선 counter 거절 대신
뒤의 chain 예외를 기대한 오류였다. 제품 검사는 그대로 두고 명시 기대를 보정한 뒤 같은 전체6파일을
재실행했다. 초기/과거223·33·실제28명령은 이번 통과 수에 가산하지 않는다.

실제28명령/28 exit0에는 exec1과 설정/현재 subject·권한/identity 읽기가 포함된다.
로컬 두 pytest 묶음과 별도다. 제품/scripts 변경0·TEST1파일 변경이며 ruff/format·diff·문서 검사를 수행한다.
전체 프로젝트 수집/전수0·새PG0·보존35DB 접근/시작/migrate/신호0이다.
SQL001..064/uv.lock·원본11/동결45를 대조했다. 감사94참조는
`/tmp/gp-active64-actual.neiGBLY4/audit-result.json`, SHA256
`d211f243b48cba63a64cd025999ce2f6dfb97f5e91a106081867cf930379b7e3`이다.
원래 PID/birth/exit·phase/JUnit·전후 source·전송/승인/terminal·원문 SHA/정리/현재성과 초기 실패를 결속한다.

**다음 P1-O3/R2:** 기존 원래 실행 자식 계약에 맞춘 로컬 수정/실패·경쟁·재시작 검증,
적격 전체 allocation/backing/위임·FD/VMA/지연/firmware·독립 end/fence와 실제 user/source/S1
Raw/archive/headACK·유실/재전송/재시작/current·중앙 비영GPU/LWS/지원 다중노드다.
이어 동일P2 공식 offline/TLS/분리DB·API/CLI/worker 여정/복구→P3/RC·최종전수를 완료한다.
같은 관측자 직접 실행·ALL/reset 반복·Unknown 우회 없이 **첫 배포판 미완료**다.

## 이전 준비 — 고정 전달물·개발 호스트 내구 원문 인수

2026-10-26 · 기준 `255e032c` · [별도 검증](../evidence/client-storage-active-packet-2026-10-26.json).

실제909 prefix를 다시 설치하지 않고 원래 설치물909/파일45·root stat/manifest SHA를 실행 전후 검사하는
**130,678바이트**의 공개 단회 전달물을 고정했다. SHA256은
`88add4931362ffdf7008a1b26a4b629f50be32c3cb71e2b12fa4295758b367e2`다.
원래 bootstrap launcher를 재사용하며 두 해석기(`rm_outer_close_decode`, `rm_root_free_decode`)만
설치물 대비 메모리 overlay로 허용한다. 기존 비활성 qualifier의 coverage 함수와 고정 활성 수집 script도
같은 새 Python 프로세스의 메모리에서만 읽는다. 설치/서비스/노드/DB·source/키 변경 경로는 없다.
이 해시와 whitelist를 이번에 Spark에서 검증했다는 뜻은 아니다. **전송/활성/GPU 시도0**이다.

원문 목적지는 개발 호스트의 owner-private/tmp뿐이다. 기존 `_write_new`의 O_EXCL/NOFOLLOW/
파일 fsync를 재사용하고 원래 directory FD에 상대 기록 → 디렉터리 fsync → 같은 파일의 전체 재읽기
바이트 대조를 마친 뒤에만 strict JSON/41-frame/기존 의미 decoder를 호출한다.
상위 symlink/`..`·비공개가 아닌 경로·부분 write/fsync/readback 오류는 해석하지 않는다.
기존/부분 파일은 덮어쓰기·삭제·재시작 채택하지 않는다. 권한 상실·해석 거절 뒤에도 이미 받은 바이트는 남는다.
이것은 시험 응답 파일이며 제품 S1/새 journal·Source 신원·물리/fence/회계 권위가 아니다.

응답은 준비 당시 고정한 cluster/node/boot 및 **synthetic** source/execution/capture UUID와 결속한다.
실제 자기 cgroup inode/level은 host의 원래 own-scope 검사와 응답의 제한된 Scope 형식으로 확인할 항목이며,
이 응답이나 임의 UUID를 실제 등록 Source/사용자 holder의 인증 원문으로 승격하지 않는다.
원문이 있어도 미관측/invalid semantics·원격 실패를 빈 성공 inventory로 처리하지 않는다.
`decoded=True`도 기존 diagnostic Inventory의 모든 physical/source/accounting=false 경계를 유지한다.

고정4351 repo파일 SHA와 별도 고정10개 임시 입력에서 **외부 임시 TEST 모듈1개 33수집/33실행/33통과**,
99phase·원래pytest exit0·경고2·6.49초/부모7.236초다. 기존 고정 collect의 TEST host/ioctl 포트에서
실제 report→원문 파일→기존 decoder를 연결했고, 전체 host 전달물의 개발 prefix 거절도 검사했다.
실제 Spark/BPF/GPU 양성은 없다. 파일/디렉터리 fsync 순서·재읽기·부분 기록·경로 교체·현재 권한 상실·
O_EXCL 경쟁·두 cold process의 옛 부분 파일 거절을 포함한다.
최초26의23통과/3실패는 strict JSON의 기존 `ProtocolError`를 TEST에서 `ValueError`로 기대한 오류다.
명시 예외를 보정하고 readback 경계를 보강한 뒤 최종33을 재실행했으며 초기 결과는 별도 보존/가산0이다.
초기 receiver와 현재 receiver SHA를 따로 보존했다. 공개 전달물 자체는 재생성하지 않았다.

감사 `/tmp/gp-active64-packet.5WzUhuNe/audit-result.json` SHA
`1ea8286b9a7b1245c828c2d2964a6f5e8cd4f76560dd4f551670dafb23a969b3`/33참조다.
기존 제품/scripts/tests는 변경하지 않았고 직전223의 코드 해시·감사29참조도 재검사했다.
직전223을 이번33에 가산하거나 전체 프로젝트 회귀로 보고하지 않는다.
새PG/35DB 접근·실제 cluster/host/DB/설치/전환0·SQL64/lock/원본11/동결45 보존이다.

**다음:** 별도 확인 중인 활성 범위가 확정되면 현재 대상/UID/boot/권한·설치물/영향을 먼저 대조하고
고정 전달물1회 → 전체 원문 내구 보존 → 기존 해석·실패/미관측 판정으로 이어간다.
원격 terminal 확인 전 같은 packet을 재전송하거나 timeout을 프로세스/자원 종료로 해석하지 않는다.
준비 기록의 `approval_received=false`/시도0과 과거 비활성 기록은 수정하지 않고 이후 실제 권한/시도를 별도 기록한다.
이 구성요소 시험 뒤에도 아래 필수 실제 user/source/S1·적격 backend/중앙 정산·P2/P3/RC 조건은 남는다.

## 이전 구현·시험 — 고정 수집 함수

2026-10-26 · v0.829 후속/schema064 · 기준 `764e6686`.
[검증](../evidence/client-storage-active-window-2026-10-26.json) ·
[고정 실행 함수](../../scripts/runtime_client_storage_window.py).

## 구현한 범위

P1-O3/R2의 실제 allocation/backing·공유/해제 자료를 얻기 위한 고정 운영자 진단이다.
이미 완료한 비활성 actual64를 반복하거나 새 hook/mode/회계기를 추가하지 않는다.
기존 `_ClientStorageCapture` 하나의 원래39+storage2/64-link를 재사용하며,
기존 공유 진단의 저수준 ABI만 재사용한다. 별도 TargetTrace/OSBlockTrace를 설치하는
기존 `probe()` 전체를 중첩 호출하지 않는다. daemon/worker/API의 자동 실행 경로는 없다.

동일 PID/TID·boot·exact580 compiled/loaded profile·원래 권한과 자기 cgroup inode/level을
검사한 뒤, 전후64 link/program/tag/miss 검증 → arm1회 → 자기 workload → seal1회 →
41개 frame 읽기1회 → 자기 capture 정리 → 원래 FD 번호/device/inode/mode 집합 복귀를 확인한다.
다른 cgroup/소유 thread·현재 권한 상실·deadline·coverage drift/miss·부분 읽기·정리 실패는 성공이 아니다.
45초는 새 동작의 admission deadline이지 이미 커널에 진입한 ioctl을 강제 중단하는 보장이 아니다.
시간 초과를 원격 프로세스 종료나 GPU 반환으로 해석하지 않는다.

workload는 자기 `/dev/nvidiactl`·`/dev/nvidia0` FD, Root2개·각 Device/Subdevice와 UUID 확인,
고정16KiB NONCONTIGUOUS/CACHED/NO_MAP 시스템 메모리1개와 동일 객체 복제1회뿐이다.
GPU VA/channel·mmap·계산·다른 사용자 자원·reset·서비스 중지/노드 변경은 없다.
source Root → destination Root → GPU FD → control FD 순서로 자기 의무를 정리한다.
기존 `_close_once`의 I/O 전 Root 소비를 재사용하므로 Free 응답 유실을 재시도하지 않는다.
Free/close 하나가 실패해도 나머지는 수행하고, 정리는 재인가/deadline 성공에 종속시키지 않는다.
Root Free 성공·FD 복귀도 물리/firmware 완료가 아니다.

## 원문과 권위 경계

반환값의 비공개 projection은 repr/report에 포함하지 않는다. 이 함수는 **decode하지 않는다**.
호출자는 기존 순수 decoder를 호출하기 전에 전체41 frame·status·같은 scope/coverage와 실패 기록을
승인된 비공개 목적지에 내구 보존해야 한다. 새 host journal이나 source/S1을 만들지 않는다.
`raw_window_collected`는 읽기/정리 결과일 뿐이고 `decoded`/`durably_retained`는 여기서 항상false다.
scope는 synthetic/unqualified이며 physical/source/S1/회계 권위도 항상false다.
나중의 실제 진단 성공을 기존 사용자/source의 인증 원문이나 allocation/fence 권한으로 재명명하지 않는다.

검토 중 host 내 조기 decode를 제거하고 원문 수집/해석을 분리했다.
기존 중앙 Raw/archive/headACK·재전송/재시작·현재 권한/CAS/멱등성·원장/Credit 경로는 변경하지 않았다.
실패는 stage/예외 type만 report에 남기고 자격·예외 원문·kernel 주소를 출력하지 않는다.

## 실제 수행한 시험

고정4349파일 SHA에서6전체파일 **223수집/223실행/223통과(신규34)**,
669phase·원래 pytest exit0·경고2·pytest108.90초/부모110.367초다.
실패 단계별 cleanup·응답 유실/no retry·FD 재사용·권한 상실·다른 cgroup·deadline·
coverage drift/부분 원문·동시8구간·cold interpreter2회가 포함된다.
동시/새 프로세스 검사는 별도 가산하지 않으며 host/ioctl/BPF 양성은 TEST 포트다.

최초196은192통과/4실패였다. 가짜 Session의 `fd` 누락으로 정리가 실패했으며,
TEST를 보정하고 모든 실패 단계의 Free/FD-close 횟수 검사를 강화했다.
중간223통과 뒤 검토에서 조기 decode를 제거했고 최종 전체6파일을 다시 실행했다.
초기/중간은 보존·최종 가산0이다. 정적 ruff/format/mypy·diff 검사 통과,
새PG0·보존35DB 접근0·전체 프로젝트 수집/실행0이다.
감사29참조는 최종/초기/중간의 source 전후·nodeid/phase/JUnit·원래 PID/birth/exit를 결속한다.
SQL001..064/uv.lock·원본11·동결45와 직전 감사104참조를 재검사했다.

## 다음 실제 작업과 종료 조건

이번 turn의 cluster/host/GPU/source/제품DB/설치/중앙 전환은 모두0이다.
기존 비활성 승인을 활성 arm/자기 할당 권한으로 간주하지 않으며, 활성 범위를 별도 구체화해 확인 요청했다.
실제909/중앙 image와 역사 Raw/Gap·Unknown/Credit/slot은 그대로다.

다음은 승인된 실제 대상/현재 UID·boot·권한·영향 대조 → 같은64 활성 수집1회 →
개발 호스트 private/tmp에 전체 원문 보존 → 기존 decoder로 원래 Root/storage/공유/Free/close와
미관측·실패/포화 경계를 판정하는 것이다. 실패 시 원격 terminal/자기 의무를 확인하고 자동 재시도하지 않는다.
이는 backend의 한 구성요소 검사이며 전체 allocation/backing·위임/FD/VMA·지연/firmware·독립 end/fence의
적격성이나 실제 사용자/S1/정산 수용을 대체하지 않는다.

같은 실제 user/source/S1의 Raw/archive/headACK·유실/재전송/재시작/current,
적격 physical composite·중앙 비영GPU/LWS·지원 다중노드 → 동일P2 공식 설치/여정/복구 →
고정P3/RC·최종전수로 끝낸다. Unknown 우회·ALL/reset 반복·선택 센서 확장은 하지 않는다.
**첫 배포판은 미완료다.**
