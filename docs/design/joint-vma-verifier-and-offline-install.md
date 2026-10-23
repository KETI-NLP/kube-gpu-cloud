# Joint VMA verifier·offline 공급·Spark 비활성 로더

2026-10-24 · v0.829 / schema064 · 기준 main `2381aecf`.
[검증 기록](../evidence/joint-vma-verifier-and-offline-install-2026-10-24.json).

## 완료 계약·구현

기존 [joint S1 통합](joint-vma-main-integration.md)의 실제 공급 공백을 닫았다.
새 observer/회계기 대신 기존 `runtime_vma_verifier_probe.py`에 명시적 `joint=True`를
추가했다. 기본 `unattached-production-vma-verifier/v1`의14map/6program·plan SHA
`15f0e92cd0065236f5df94a9f7273fbe7affb4e27a3617c7b30713dcc7051a4b`는 유지한다.
새 `unattached-production-vma-joint-verifier/v1`은 실제 production builder·정확 shape의
18private map/10program(mmap·close·open·dup·free의 entry/return)을 사용한다.

닫힌 profile·정확 primitive 타입/필드·순서·shape·bytecode hash/relocation을 첫 효과 전에
검증한다. 입력을 고정 snapshot으로 만들고 이후 각 효과/발행 전 caller plan 변조를 거절한다.
원래 current/PID/thread 검사·효과 직후 소유FD 기록·역순 정리·close 실패 소비/재시도 금지는
그대로다. 권한 상실도 자기 정리를 막지 않는다. UAPI는 create/load/info뿐이며 attach/update/
pin/arm/GPU 호출은 없다. packet은 현재 코드/plan을 포함하고 cold 프로세스가 과거 성공
report를 권위로 채택하지 못한다. operator 전용이며 새 API/CLI·서명 cache·source·중앙
usage/release·원장/Credit·CAS/멱등성/불변 이력/원자 회계·감사 경로 변경은 없다.

## 실제 로컬 시험

보정 전2수집/2실행/2실패를 재현했다. joint 선택 부재와 기존 fake capture의 `capture.joint`
누락이다. fixture에 원래 기본값을 명시했으며 production 검사를 완화하지 않았다.
신규68건은 모든 map18/load10 실패 지점·current 상실·입력 변조/실행 중 변경·기존 plan
골든·정확 bool·새 namespace와 실제 cold subprocess를 포함한다.

최종 원래session48175/PID3973510은 **12전체파일586수집/586실행/586통과**,
1758 setup/call/teardown phase·pytest/driver exit0·JUnit23.157초·경고2다.
source4154 SHA는 전후 동일하며 Ruff/format3파일·mypy1모듈·diff도 통과했다.
예비117통과/이전514는 합산하지 않는다. 최초 mypy2오류는 Scope 인자를 명시해 해결했고
그 명령에서는 pytest가 시작되지 않았다. 이번 **전체 프로젝트 전수/PG/SQLite fixture0**이다.
fake UAPI/합성 양성은 실제 클러스터 권위가 아니다.

## 공식 공급·단회 ARM 설치

clean2381aecf/source4153에서 wheel7·native AMD/ARM 각3·공식 V6 캡슐을 빌드했다.
각 artifact45+manifest1·payload894·동결 lock dependency wheel31·자격/키0이다.
source4153·도구161·기존 upstream/Go 입력은 빌드 전후 유지됐다. 이후 변경은 operator와
시험뿐이며 **package/native/lock은 최종586 소스와 같다**. 전체 source가 같다고 하지 않는다.

| V6 | byte | SHA256 |
| --- | ---: | --- |
| AMD | 144046080 | `61584d87150f43e72be7fde8d13383d7cd1c94a6267fb445043a4aa85801b275` |
| ARM | 138577920 | `35c5352400f2ea133dbe119a27924e2e16901ba6ffe96701658a9b78d8ab0c78` |

ARM manifest는 `b2f048eacd1d3947029d83610f9d0b13b271cd97c4bed26182819144d47a784e`,
payload SHA는 `0400295be08939c0e6cb0d407b1bbf7fc3802e2c0b2bae0c15922a9230a5e60e`다.
AMD fresh wheel-only offline 환경의 CLI27·최상위 import7/runtime42·복구 help3을 실행했다.
개발 dependency bridge/live DB·cluster 사용0이며 AMD host 설치는 하지 않았다.

Spark의 현재 승인·node/helperUID·boot1c87abbf/restart3·kernel7.0.0-1019/driver580.178.04·
module·parent/Secret/제품5개 UID/spec/image/Ready를 전후 대조했다. 기존 승인 hostPID/
AppArmor Unconfined/SYS_CHROOT·SYS_PTRACE·SYS_ADMIN/RO root/정확RW platform-parent
범위로 공식 ARM을 새 prefix
`/var/lib/gpu-platform/runtime-pilot-0400295be08939c0e6cb0d407b1bbf7f`에 **단회 비활성 설치**했다.
CLI27/payload894·전체 artifact/payload SHA·critical import19·기존35frame/새37frame355856byte·
native 버전3/config dump·authority FD 없는 frontend 예상exit2를 확인했다.
daemon/source/key 생성·시작0·DB/PVC/RBAC/노드/드라이버/서비스·Unknown/Credit/slot 변경0이다.

임시 PodUID68504c27-d624-4936-8ff9-383d16dd904f/deny-all 정책UID0e5a0172-5171-4033-b7de-f6358787aa16은
원래UID 조건부 정리/부재다. 새 prefix/빈stage는 보존했다. 두 inode readback은 **모두 UID 정리 후**이며
같은 inode11803068/owner0/mode0700이다. 정리 전 pin은 측정하지 않았다. 기존31설치/parent
digest·제품5개는 유지됐고 중앙image는 미전환(API generation19 등 그대로)이다.

## 서로 다른 실제 증거: verifier10과 unarmed58

공개 packet67310byte/SHA
`9a95254ed17cd295ac2f69032f7797034faa68fc18eb5a6ba1a7be3dada0a88c`로 실제 kernel verifier에서
18map/10program 모두 errno0·소유FD 정리를 확인했다. plan SHA는
`ab74b7e29a561cf8e13895a9df123fa53702d0a3ba3074e9a833461e05b31bd1`이다.
이 단계 attach/arm/sample/GPU/host파일 변경은0이다.

이어 설치된 prefix Python/894payload만으로 whole loader58link를 실제 장착했다.
kernel probe miss/BPF recursion miss0·준비 중 추가FD273·native arm word0을 확인한 뒤
원래 close로 정리·**원래 FD 집합 복귀**를 확인했다. scope는 합성/미적격이다.
arm/seal/VMA sample·GPU compute/NVML/ioctl·source/S1/Raw 발행0이다. 기존54 재실행0이다.
신규 node-global4지점은 builtin vm_area_dup/free entry/return이며 shared map value 증가24128+
trace128byte다. key/allocator/perf/JIT/CPU 비용은 제외한다. unattached map value capacity310760byte도
총메모리 측정치가 아니다. 이 성공은 independent allocation/end/fence 권위가 아니다.

## 실패·복구·감사

최초 preflight는 deployments의 빈 이름 인자로 실패했다(14명령 중13성공/1실패·효과0).
wrapper만 고친 새 preflight2는32명령 성공했다. 설치는 exit0이었지만 후속 readback wrapper가
앞선 verifier와 같은 `verify-command-001.json`을 쓰려다 O_EXCL FileExistsError로 중단됐다.
기존 기록은 보호됐고 원격 readback은 실행되지 않았다. 새 config view1건 결과는 미기록으로
성공/실패 집계에서 제외한다. 최초 pipeline 실패/verify exit1은 그대로 보존한다.

finally에서 임시UID2개를 정리한 뒤 기존 helper·고유 phase로 readback/native smoke/사후readback/
unarmed loader/postcheck를 완료했다. **재설치·새Pod 재생성·loader 반복0**이며 finish terminal exit0이다.
실제 기록419명령=418exit0/1exit1·미기록읽기1건 별도, 하위 terminal19개=18exit0/1exit1이다.
문서 전 감사 `/tmp/gpj-actual.eolNkYAe/audit-result.json` SHA
`d755bf84d450f10cb6026a2915b399e7be247e83106edabba56558739692270a`가638참조의 원래 terminal/
JUnit/phase·두 source cohort·산출물/실제/실패/정적검사를 결속한다. 감사기의 최초 preflight 파일명
오기는 로컬 집계만 실패했고 원래 이름으로 고쳤다. 제품/실제 시험 재실행은 아니다.
이 감사를 문서/HEAD 변경 후 현재성 guard로 재사용하지 않는다. SQL001..064/uv.lock/원본11/
동결45·보존35DB·역사Raw/Gap/source365 보존·source365키/원문 읽기/반출0이다.

## 미완료·다음 개발과 시험

완료 ABI/verifier/비활성 설치/장착을 반복하지 않는다. **P1-O3/R2 개발**은 현재 driver/device에
적격인 독립 backing/allocation·공유/위임/pool/deferred/GSP/end/fence 생산자다. Spark exact R580
ALL 입력 거절·TITAN 현 NVML v1 한계·실제 import 보유 중 RM census0을 부분 목록/quiet/추가
reset으로 치환하지 않는다. 모든 역사Unknown=0/unrelated heap0을 새 종료 조건으로 추가하지 않는다.

**다음 시험**은 backend 실패/경쟁/재시작, 정확894 중앙37frame parser 공급/current CAS,
정상 admission/원래 source FD 창의 같은 사용자/source/epoch/holder·post-arm VMA/clone→
native seal/S1/Raw COMMIT/archive/headACK/유실·재전송/재시작/current·적격end/fence·비영 중앙
GPU 정산/실제 다중노드다. 이어 **동일 설치 P2 사용자 여정→P3 공동 복구/무결성/RPO-RTO·
동시/in-flight·최종 전체 회귀/RC**다. API404/Pod 종료/관측누락/boot/fixture를 물리 반환·차단으로
해석하지 않는다. 실제 source/S1/물리/정산 수용은 이번0이며 **첫 배포판은 미완료**다.
