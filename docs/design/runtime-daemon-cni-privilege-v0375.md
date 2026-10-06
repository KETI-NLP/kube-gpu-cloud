# v0.375 — 원래 daemon의 명시 CNI 실행 프로파일

2026-10-06 KST, 기준 `0f83ef6`, DB schema062.
[검증](../evidence/runtime-daemon-cni-privilege-v0375-2026-10-06.json).
P1-O3의 실제 non-host-network CNI에 필요한 기술적 실행 권한을 기존
`runtime_daemon_process.OriginalDaemonProcess`에 연결했다. 새 상태 권위·observer·key·journal·
회계기·일반 privileged helper·자동 재기동·incoming CRI 권한 승격은 없다.

## 계약과 영향

기본 `metadata-only-v1`은 기존 CapE/P/I0·NNP1을 유지하고 ambient0도 검사한다. bounding은
기존과 같이 유지한다. 설치기가 명시 선택하는 `rootful-cni-v1` 하나만 추가했으며 임의 mask/
cap 목록·bool/int/미지 프로파일은 생성 전에 거절한다. 자식 E/P/bounding은 정확히
SYS_ADMIN·NET_ADMIN·NET_RAW(`0x203000`), inheritable/ambient0·NNP1이다. SETPCAP은
bootstrap의 bounding 축소에만 필요하고 실행 daemon에 남기지 않는다. native caller의 기존
독립 admission mask/현재성·source·OS deadline·Signed Owned·중앙 usage/release는 변경하지 않는다.

Linux의 namespace/mount 권한과 네트워크 설정/raw socket 권한은 별개다.
[Linux capability 문서](https://man7.org/linux/man-pages/man7/capabilities.7.html)를 기준으로
고정 프로파일을 구성했다. NNP가 기존 권한 사용을 없애지는 않으므로
[kernel NNP 문서](https://docs.kernel.org/userspace-api/no_new_privs.html)와 별개로 E/P/B/I/A를 검사한다.
이는 모든 CNI plugin의 충분 권한 검증이나 syscall/객체별 sandbox라는 뜻이 아니다.
SYS_ADMIN은 넓은 권한이고 NET_ADMIN은 인터페이스/route/firewall, NET_RAW는 raw packet 접근에
영향을 준다. v368의 native10+PTRACE 접근 프로파일과 같지 않다. 실제 적용 시 추가 네트워크
효과·대상 namespace·plugin/route/firewall·반환 절차를 기존 격리 pilot 승인과 대조해야 한다.
이번에는 host/root network·cluster Pod·RBAC·mount·실제 설치를 변경하지 않았다.

생성 전 original root UID/GID·현재 calling-thread E/P/B의 CNI3+SETPCAP을 요구한다. prefix/
config/ELF pin과 기존 creator thread namespace/cgroup을 재검사한다. CNI config는
`netns_mounts_under_state_dir=true`, 같은 prefix의 `/cni/bin`·`/cni/conf`만 허용한다. 전체
config·plugin bytes의 독립 설치 승인은 여전히 필요하며 hash 하나로 정책 승인을 대체하지 않는다.
원래 pidfd 확보 후 고정 bootstrap만 진행한다. 자식에서 ambient를 비우고 bounding을 축소한 뒤
E/P를 설정하고 exec한다. 부모의 cap/namespace는 바꾸지 않는다. current는 같은 held child의
kernel status와 profile pin을 검사한다. 부족 권한/설정 오류는 log/spawn 전에 거절한다.
profile/current가 철회돼도 own held pidfd stop은 기존과 같이 분리되며 timeout/종료는 반환이 아니다.

## 로컬 kernel·실패·경쟁·설치 검증

새 시험32건은 임의 프로파일7·실제 non-root 거절1·자식 TEST user namespace24다. 양성9는
고정 권한의 TEST ELF에서 추가 fork/exec 후에도 E/P/B/I/A/NNP를 검사하고, 그 자식만 새 netns를
생성해 raw socket·loopback 설정을 수행한다. 부모 netns는 동일하고 veth/route/firewall/보존
netns mount는 만들지 않는다. profile drift·6 status drift·32 start 경쟁·동일 own stop/재기동 거절을
검증한다. 부족 E/P/B의4bit×3·부적합 CNI config3은 효과 전에 거절한다.
이는 local user namespace의 capability 증거이며 초기 host user namespace 권한이나 actual
original source/CNI plugin/RunPodSandbox/native CPU/GPU/정산 수용이 아니다.

최초 관련68건은49통과/19실패였다. TEST user namespace에서 host-owned Python 실행 파일의
owner가 unmapped여서 기존 kernel 신원이 거절됐다. 신원 검사를 낮추지 않고 exact-byte TEST
interpreter를 mapped owner로 복사했다. 두 번째3건은 system site의 오래된 typing_extensions
충돌로 실패했고 -I/-S·명시 TEST dependency site로 보정해3/3, 이후32/32를 확인했다.
초기 결과는 최종 관련 결과에 합산하지 않는다. source1,209 고정·12파일 최종346건을 수집/
실행했고 모두 통과했다. 실패/오류/skip0·현재 전체396파일9,780건은 수집만이다.
전체 Ruff/format1,040·제품 mypy515가 통과했다. 이전 source 통과를 합산하지 않는다.

최초 private 보호 checker는 count의 기계적 치환이 commit literal까지 바꿔 git 조회에 실패했다.
제품이나 보호 파일을 바꾸지 않고 치환 범위를 제한한 뒤63/11/45/native62/history를 확인했다.

새 offline 제품7/의존31/console27/payload591의 공식 로컬 API/CLI/worker 여정·dump/restore와
disposition gate를 검증했다. 첫 sandbox PG 기동 실패는 보존하고 다른 새 `/tmp` fixture에서
통과했다. 별도 Unix bind의 sandbox EPERM도 확인했다. 새 wheel-only 설치의 제품 module에서
같은 실제 TEST user/net namespace 권한/exec·own stop을 통과했다. 개발 bridge는 사용하지 않았다.
모의 runtime/합성 external artifact·로컬 PG이며 actual P2/P3/RPO/RTO 수용은 아니다.

## 실제 상태와 남은 필수 작업

11:35:49 UTC 같은 target/subject/namespace/node UID/boot·API image350/UID·exec 권한을 전후
대조하고 실제 API TLS live/ready200·두 node Ready·제품 namespace Ready Pod6를 확인했다.
제품 역할 REPEATABLE READ/READ ONLY는 schema062·Unknown 예약/Credit1씩·적격 LWS0·
usage/ledger0이다. 선언된 두 node/GPU0는 물리 반환/fence·노출0·예산 격리 증거가 아니다.
이번 actual DB DML/새 admission/node exec/host·권한·credential/Unknown 변경0이다.
image350/node payload9b8e9c8/native pair365/원래 원문을 교체하지 않았다.

다음 P1-O3은 원래 적격 source/Owned/현재 중앙 복구와 이 명시 프로파일의 **actual** CNI/plugin/
original caller·service·lease·native/OS 연결이다. 기존 IO 전 current/Pod-LWS 검사를 중복하지
않는다. 현재 부적격 실행의 재기동/새 namespace·tenant·DB 우회/SQL·timeout Unknown 해제나
새 source로 과거 Gap을 소급 증명하지 않는다. 최초 병렬 Publish 거절의 부하/실패 재현도 남는다.
same 적격 LWS actual full CPU/실패·복구 → 독립 GPU allocation/fence·비영 중앙 정산/멀티노드 →
동일 offline P2 공식 여정 → 실제 P3/RPO/RTO·고정 RC 전체 회귀다. 첫 배포판은 미완료다.
