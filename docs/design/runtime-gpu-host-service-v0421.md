# v0.421 — 동일 GPU host member의 운영 서비스 수명 주기

기준 `0c62c64ce9df8560af13b8890bf8eb251d384ecf`/schema062.
[현재 상태](status.md)/[남은 필수 티켓](../handoff/sol-development/04-remaining-work.md).
[검증 증거](../evidence/runtime-gpu-host-service-v0421-2026-10-08.json).

## 닫는 누락과 구현 경계

v419/420 concrete assembly는 기존 member/source를 구성하지만 listener 생성·enrollment 게시·
준비 확인·worker 중지/재시작을 묶는 GPU 운영 서비스는 없었다.
`OriginalGPUHostRuntime.member_service()`와 `OriginalGPUHostService`가 이 수명 주기를 제공한다.
새 GPU 실행기·lease·source grant·key·journal·회계기를 만들지 않고 같은 original runtime,
creation lease, native inputs, 중앙 준비 조회, member/source, enrollment owner를 재사용한다.

이는 trusted typed 설치 API다. startup CLI의 `--serve`는 여전히 metadata supervisor이며,
닫힌 JSON에서 original source/admission/S1·first/restore custody·canonical CNI/native OS를
자동 공급하는 설치 연결은 미완료다. 이번 서비스 추가를 실제 GPU runtime 기동으로 표시하지 않는다.

설치자가 기존 `SandboxServiceLayout`의 서로 다른 네 root와 원래 pin, 기존 factory/handoff,
central remote/archive·upstream/options/runtime environment·shim/caller 정책을 공급한다.
서비스는 source namespace/enrollment·launch namespace를 포함한 기존 private directory의
nofollow pin/UID/GID/0700을 확인하며 directory를 생성하거나 발견한 객체를 채택하지 않는다.
전체 입력의 exact type/opaque original identity와 mutable binding/pin 값을 고정한다.
모든 정책 검사는 PID 확인 뒤 I/O 전에 시작하며 기존 lease loss/COMPLETE host admission을 유지한다.

## 설치·게시·경쟁·재시작

서비스는 socket I/O 전에 같은 original lease에 한 번 바인딩한다. 기존 legacy direct plan은
service가 없을 때 보존하지만, service가 바인딩되면 그 설치 thread와 동일 입력만 builder를 구성한다.
다른 service/legacy callback/direct builder가 같은 lease를 가져가는 경로를 거절한다.
설치 시도를 첫 I/O 전에 소비하며 어떤 부분 실패도 재설치·unlink·rebind로 회복하지 않는다.

고정 service root에 `native`, `launch`, `source`, `enroll` 네 private SOCK_SEQPACKET listener를
독점 bind하고 원래 inode·0600·listen·nonblocking·pin을 확인한다.
기존 이름이 socket/일반 파일/기타 어느 inode이든 거절한다. 실패 전에 보존한 원래 FD/경로와
실패 단계의 inode를 유지하고 중앙 준비 조회·게시가 일어나지 않은 실패를 구분한다.
구성 중 builder는 기존 lease가, 반환된 plan/assembly/owner는 서비스가 보존한다.
아직 enrollment가 없으면 member/source는 생성하지 않는다.

`start()`는 기존 immutable enrollment record의 CAS publication 후 원래 owner thread를 시작하고,
실제 `_accept_current()` 완료의 `accept_ready`를 확인한다. 준비 제한 시간은 관측 실패일 뿐
thread 취소·native 재시도·GPU 반환 권위가 아니며 원래 thread와 시도를 유지한다.
`stop_worker()`는 같은 worker와 수락된 작업을 join/drain한다. timeout/kill/cancel을 사용하지 않는다.
worker 재시작은 동일 plan/assembly/member/source/네 listener·immutable record inode/bytes를 재사용한다.
whole creator/host 소실은 이 서비스를 새로 구성해 채택하지 않고 기존 signed recovery를 따른다.

`close()`는 drain 후 자신이 소유한 metadata와 listener FD만 닫는다. 원래 기록/socket inode와
부분 이력은 지우지 않고 borrowed host/runtime/manager/key/journal은 닫지 않는다.
닫힌 metadata 서비스의 원래 reference는 lease에서 유지하지만 listener 생존을 signed Owned cleanup의
추가 권한 조건으로 만들지 않는다. close/FD 소멸/ACK를 GPU 물리 반환·hold 해제로 해석하지 않는다.

## 증거 수준과 실제 적용 전제

새 시험은 실제 로컬 Go daemon/store·pidfd·Unix socket·원래 receipt·불변 record를 사용한다.
host/S1/PID1·central preparation·Pod·GPU 양성은 명시적 TEST fixture이며 실제 allocation/fence 증거가 아니다.
현재 source와 fresh offline prefix의 회귀·payload·정적 검사 결과는 연결된 검증 자료에 기록한다.
전체 시험 수집과 실제 관련 실행, 제품 prefix import와 TEST dependency-site/peer repo import를 구분한다.
공식 완전 offline API/CLI/worker 사용자 여정과 전체 회귀의 이번 재실행을 주장하지 않는다.

고정 source1,291·관련18파일 source573/573·417.749초와 새7제품31의존성 offline prefix573/573·412.604초가 통과했다.
신규19 양쪽 통과·사례 동일·각 원래4 Popen terminal/JUnit·실패/오류/skip0이며 제품 module384는 새 prefix다.
627payload/current7wheel 일치·Ruff/format1,127/mypy551·보호63/11/45/native62/history·직전 private88항목 대조가 통과했다.
전체440파일11,144는 수집만·전체 회귀 실행/통과0이다. 이 수는 관련573 실제 실행과 별개다.

최초 예비9건은8통과/1실패였다. TEST teardown이 worker drain보다 owner close를 먼저 호출해
primary 오류를 가렸으며 동일 worker drain을 추가해 원래 실패를 분리했다.
별도 재시작1건의 실패는 원래 Go TEST driver가 이미 begun인 source에 두 번째 Begin을 보내는
지원하지 않는 기대였다. 두 번째 Begin 수용을 주장하지 않고 같은 저장 receipt를 같은 lease 안에서
재생하는 시험으로 수정했다. 제품 권한 gate를 완화하지 않았다.
예비17/19 통과·첫 Ruff import2/mypy typing3 지적도 별도로 보존하고 최종 사례 수에 합산하지 않는다.
기존 v419 최초 pre-builder 거절의 원인은 여전히 미확정이며 이번 서비스로 소급 해결했다고 표시하지 않는다.

이번 increment의 실제 cluster/host/GPU·제품 API/managed DB 접촉·mutation은 0이다.
마지막 실제 image350/node capsule416은 이전 기록이며 이번 wheel rollout/현재성 검증이 아니다.
기존 Unknown/CreditExposureUncertain은 마지막 v418 API 기록이고 이번 fresh 조회/해제는 없다.
SQL001..062/uv.lock·원본11·동결45·native62·기존 원문/실패/Gap을 보존한다. 보존35DB에 접촉하지 않는다.

hostPID·AppArmor Unconfined·SYS_CHROOT/SYS_PTRACE/SYS_ADMIN·RO host root·RW 정확한 platform-parent의
같은 격리 pilot 승인은 재요청하지 않는다. 실제 효과 전 원래 UID/boot/subject/권한·영향을 대조한다.
다른 경로/host/권한을 포괄 승인으로 확대하거나 기존 Unknown을 새 tenant/project/SQL로 우회하지 않는다.
live-session7을 legacy runtime8 complete Known으로 복제하거나 새 source로 과거 누락을 소급 증명하지 않는다.

다음 **P1-O3 공식 actual 설치 연결**은 node 초기 설치와 current user LWS 조건을 분리하고,
original source/admission/S1·signed first/restore custody를 이 서비스와 canonical CNI/native OS에 공급하는 것이다.
이후 actual daemon/whole-owner 소실·GPU 집행·전체 반환·기존 중앙 적격 비영 정산·지원 멀티노드,
같은 actual P2 사용자 여정 → P3 배포/복구/RC·최종 전체 회귀가 남는다. 첫 팀 배포판은 미완료다.
