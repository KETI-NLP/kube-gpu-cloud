# 사용자 runtime의 고정 native 실행 연결

2026-10-04 KST, 기준 `8b686b4`, 증분 v0.280이다. [검증 기록](../evidence/scoped-native-runc-v0280-2026-10-04.json),
[최신 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
기존 [runtime guard](scoped-runtime-guard-v0279.md)에 실제 ELF subprocess를 호출하는 전용 어댑터를 연결했다.
현재 권한과 내구 intent를 건너뛰는 공개 entry는 없고 새 중앙 권위·journal schema·회계기도 없다.
**native transport의 로컬 수용이며 노드 handler 설치·live source/head·독립 OS deadline·실제 GPU 반환 수용은 아니다.**

## 고정 실행 범위

`gpu_platform_agent.scoped_runc.ScopedRunc`는 설치 custody가 제공한 하나의 RuntimeTarget·binary SHA·runtime root와
bundle directory pin을 고정한다. 매 호출에는 operation만 받고 target·argv·추가 flag·authority를 받지 않는다.
공개 `invoke`는 기존 guard의 같은 provider lease 아래에서 현재성·기존 intent/result 재개를 거친다.
provider 없는 자동 live backend·CLI·호스트 daemon·API/worker wiring은 없다.

Create는 고정 bundle과 container ID, Start는 같은 container ID, Kill은 고정 KILL signal, Delete는 force 없는 호출,
State는 fresh 호출만 지원한다. Run/Exec/Restore/Resume/Update/Checkpoint와 임의 option은 거절한다.
Kill 성공은 init signal 전송 결과이지 cgroup의 모든 process·열린 GPU 접근 또는 모든 generation 반환 증거가 아니다.
Delete 역시 실제 반환·정산 권한을 만들지 않는다.

binary는 최대64MiB의 regular/single-link ELF이며 owner·mode·읽기 전후 inode/size/mtime/ctime와 설치 SHA를 검사한다.
동일 bytes를 Linux sealed memfd로 만들어 실행하므로 검증 뒤 pathname 교체나 in-place 쓰기로 실행 bytes가 바뀌지 않는다.
shell/script나 unsealed/disk fallback은 없다. libc와 Linux UAPI를 사용해 Python 빌드의 memfd wrapper/constants 생략도
처리한다. kernel이 생성/seal/exec를 거절하면 닫힌 실패로 남고 정책을 낮추지 않는다.
동적 loader/library·OCI hook·rootfs·mount/device semantics의 승인까지 이 binary SHA가 대신하지 않는다.

모든 path component를 no-follow FD로 연다. private leaf의 owner/mode/device/inode pin을 재시작에도 유지하고
replacement root/bundle로 자동 재기준화하지 않는다. 공유 ancestor는 통상적인 sticky `/tmp`만 허용하며 sandbox의
namespace-mapped owner를 root라고 가정하지 않는다. binary는 runtime root/bundle 안에 놓을 수 없다.
root와 bundle은 겹치지 않는 provider 전용 private directory여야 한다. 기존 containerd의 공유 root를 지정하지 않는다.

Create/Start는 원래 OCI config.json의 최대1MiB·private regular/single-link·SHA를 검사한다. 같은 bundle FD를 native
프로세스에 전달하고 호출 뒤 pathname pin과 spec identity/SHA를 다시 검사한다. 모든 writer를 같은 custody로
직렬화해야 한다. 비협조적인 동일 UID/root writer에 대한 spec 원자 봉인까지 구현한 것은 아니다.
effect 뒤 변경 감지는 실행이 없었다는 증거가 아니라 Unresolved다. 원본 bundle이 없어도 Kill/Delete/State에는
launch spec 조건을 다시 요구하지 않지만 현재 exact ownership/permission·root pin은 생략하지 않는다.

## 준비 시간과 내구 결과

binary/spec 준비 시간이 원래 시작 기한을 연장하지 않도록 guard의 `invoke_checked` port를 추가했다.
어댑터 준비 뒤, process launch 바로 전에 **같은 lease**에서 현재 권한/소유·allocation/source/독립 deadline·fence·
scope와 원래 start_before/expiry 및 clock regression을 재검사한다. 기존 단순 native port의 호환성도 유지한다.
이 port는 callback 검사이지 live currentness를 공급하는 구현이 아니다.

stdin/stdout/stderr는 DEVNULL이며 cwd와 최소 PATH/LANG만 고정한다. 부모의 token·LD 환경·임의 출력은 상속하지 않는다.
native CLI timeout은 최대30초로 제한하고 해당 자식 process group만 종료·wait한다. CLI 종료로 container나 GPU 반환을
추정하지 않는다. timeout/signal/검증 실패/result commit 손실은 기존 guard의 Unknown 또는 Unresolved로 남긴다.
Known은 현재 권한/소유 확인 뒤 재실행하지 않고, 미확정은 시간 경과·State 부재로 성공 합성하거나 재시도하지 않는다.
독립 deadline은 이 timeout 또는 Python clock과 별개의 OS 집행이어야 한다.

기존 BoundaryJournal은 명시적인 synthetic binding/receipt 계약이고 NodeJournal은 관측 기록이다.
AllocationOutbox는 fact 전달/ACK이며 runtime effect intent store가 아니다. 이 셋을 그대로 live grant라고 이름만 바꾸거나
관측 ACK를 native 결과로 가져오지 않았다. 후속 provider는 기존 불변 dispatch 기구를 재사용하면서 실제 custody와
정확한 source/head·allocation 원문 및 독립 deadline의 native 검증을 연결해야 한다. 이번 긍정 SQLite provider는 시험 전용이다.

## 실제 실행한 검증

신규69·최종8파일 수집/실행/통과256/256/256·21.88초·exit0·실패/오류/건너뜀0·경고2다.
전체6,438는1.45초 수집만이며 전체 회귀 또는 고정 RC 통과가 아니다. 선행61/151통과를 합산하지 않는다.
초기 namespace-mapped `/tmp` owner 및 fixture import 오류 각61건과 Python memfd wrapper 생략으로46통과/15실패였던
시험은 보정 후 결과로 대체했다. 단순 fixture 실패를 실제 클러스터 장애로 해석하지 않는다.
Ruff/format3파일·mypy2source·diff check를 통과했다. 새 `/tmp` PostgreSQL만 사용하며 보존35DB는 기동/migrate하지 않았다.

실제 C ELF fixture process로 fixed argv/FD·환경·출력 차단·timeout/signal·32경쟁의 native1회·Known/Unresolved 재개·
commit 전후 응답 실패·준비 중 source/권한/fence/clock/기한 변경·effect 뒤 spec 변경과 FD 누수0을 시험했다.
ELF fixture는 container runtime·allocation/fence·GPU authority 증거가 아니다.

개발 호스트의 실제 `/usr/bin/runc` v1.3.5도 sealed transport를 통해 새 private `/tmp` root의 State만2회 호출했다.
native exit는 둘 다1이고 root/bundle entry0·binary SHA 불변이다. test-only custody 아래의 없는 handle 조회이며
Create/Start/Kill/Delete·host runtime socket·클러스터/node·GPU·managed DB·source key/원래 Secret 접촉·변경0이다.
실행 중 노드의 runc 신원 또는 실제 container Create/Start 호환성·FD 격리 수용으로 확대하지 않는다.
모든 allocation/deadline/physical release/settlement verified flag는 false다.

SQL/lock63·원본11·동결45·원래 capture receipt/journal·raw/key/outbox/Gap·Unknown을 보존했다.
package v0.263·actual image v0.259/schema062는 유지하고 새 agent source1개는 미배포다.
private JUnit/수집 요약/native State proof·보존 감사는 `/tmp/gp280.mm5d86`에 남긴다.

## 다음 필수 연결과 실제 설치 영향

다음 P1-O3는 provider lease를 기존 불변 dispatch 기구와 current allocation/source head·독립 OS deadline에 연결하고,
CPU Create/Start·직접 호출 우회·controller 단절/재시작·FD와 모든 generation 검사를 수행하는 것이다.
새 handler의 binary/root/spec custody·지속성·rollback과 containerd config/reload/restart 및 system/static Pod 영향을
실측 diff로 기존 격리 pilot 승인에 대조한다. 아직 구체화되지 않은 전역 NRI 강제·기존 advertiser 교체를 자동 도입하지 않는다.
같은 읽기/ACK/설치를 재실행하거나 같은 승인 질문으로 진행을 늦추지 않는다.

이어서 두 노드의 실제 전체 GPU 반환·사용자 LWS 전체 source/session/rank/Pod 현재성·같은 실행의 기존 중앙 비영
usage/release/원장/Credit 정산을 수용한다. 지원 GPU 다중 노드·동일 설치의 P2 사용자 여정/P3 배포·복구와 source를
고정한 전체 RC는 미완료이며 첫 배포판 목표를 CPU transport 수용으로 축소하지 않는다.

## upstream 근거

native argv는 [runc v1.3.5 Create](https://raw.githubusercontent.com/opencontainers/runc/v1.3.5/create.go),
[Kill](https://raw.githubusercontent.com/opencontainers/runc/v1.3.5/kill.go),
[Delete](https://raw.githubusercontent.com/opencontainers/runc/v1.3.5/delete.go)의 좁은 계약을 검토했다.
Start 원문은 이번 요청에서 cache miss였으므로 조회 성공 자료로 기록하지 않는다.
sealed FD의 flag/constant는 [Linux memfd UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.8/include/uapi/linux/memfd.h)와
[seal UAPI](https://raw.githubusercontent.com/torvalds/linux/v6.8/include/uapi/linux/fcntl.h)를 따른다.
upstream 검토나 개발 호스트 State는 actual k3s1 node의 실효 집행 증거가 아니다.
