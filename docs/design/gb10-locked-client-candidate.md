# GB10 독립 backend — 필터 전 client 순회 후보와 실제 미적격 경계

2026-10-23 KST · 기준 `3fb9207` · v0.829 후속 · schema064. [검증 기록](../evidence/gb10-locked-client-candidate-2026-10-23.json).

사용자가 **기존 pilot 보존·위험을 분리한 새 수용 대상과 GB10 독립 증거 backend의 설계/구현 방향을 승인**했다. 같은 방향의 승인을 다시 기다리지 않는다. 이번 증분은 후보 수집기/실패 시험 구현과 실제 지점 적격성 확인이다. **현재 Spark에서 동작하는 반환 backend, 신규 설치, P1 완료가 아니다.**

## 기존 RM 결과에서 빠진 부분과 구현

읽은 NVIDIA 580.178.04 원본 `gpu_rmapi.c`의 `gpuGetProcWithObject_IMPL`은 shadow client 목록을 First/Next로 순회한 뒤 kernel/internal client와 GPU/device/class가 맞지 않는 client를 제외한다. `subdevice_ctrl_gpu_kernel.c`의 GET_PIDS 경로는 API/GPU lock을 요구한다. `rs_utils.c`의 First/Next는 lock-protected shadow list를 사용한다. 이 원문 설명이 현재 노드의 해당 함수/잠금/실행 적격성을 자동 입증하지 않는다. 원문3개 해시는 private audit에 보존했다.

[고정 바이트코드](../../packages/agent/src/gpu_platform_agent/rm_locked_client_program.py)와 [명시적 후보 수집기](../../packages/agent/src/gpu_platform_agent/runtime_rm_locked_clients.py)를 추가했다. 기존 `_UVMTrace`의 owned FD·현재성·link/tag/cookie·kretprobe/BPF miss 검사·역순 정리를 재사용한다. 기존 RM user-client probe가 자기 metadata root/device/subdevice를 생성/정리하는 경로도 그대로 사용한다. 새 회계기·journal·API·CLI·SQL·설치 기본값은 없다.

후보는 ARM64 공개 C 인수/반환 ABI의 원래 GET_PIDS 순회를 관측한다. 직접 kernel list를 걸어가거나 RmClient 구조체 내부를 읽지 않는다. 원래 First/Next가 반환한 **포인터 셀8byte만** 읽고, client/셀 중복은 sweep별로 분리된 private NOEXIST key 공간에서 검사한다. 순회 번호·query class·건수·native status만 외부로 투영한다. PID·주소·이름·client 내용은 새 lane으로 내보내지 않는다. 서로 다른 sweep의 같은 주소를 동일 수명/세대로 묶지 않는다.

고정 지점은 `gpuGetProcWithObject_IMPL` entry/return, First return, Next entry/return의5개다. 모두 원래 observer TGID/TID로 제한하고 비상속 own-thread perf event를 사용한다. 다른 thread/process는 map 접근 전에 제외한다. 미종료·재귀·중복·잘못된 Next 인수·누락·read 실패·hash 포화·상한 초과는 뒤의 정상 호출로 덮을 수 없다. 단회 sample은 실패해도 재시도/rearm하지 않는다. fork/thread는 부모 map을 채택할 수 없다.

예상 자원은 임시 map3개·관측FD18개이며 영속 pin/tracefs 쓰기·host 파일 설치·새 CAP/RBAC/mount가 없다. 최대8 sweep·각 완료 client256개다. overflow를 거절하는 추가 셀 읽기1개를 포함해 최대8×257×8byte의 셀 읽기로 제한된다. 정상 wrapper는 기존 probe의2 sweep만 수용한다. 빈 First/건수0을 디바이스 유휴로 해석하지 않는다.

`Traversal`의 complete_GPU_inventory/source_authenticated/physical_authority/accounting_eligible은 생성 인수로 올릴 수 없는 false다. 이 결과는 **필터 전 순회 건수 후보**이지 client privilege/GPU 소속·backing·Unix FD/VMA 수명·GSP completion·독립 fence가 아니다. 기존 `physical_declaration`, RM-only source 거절과 original Close/end/fence 경로를 변경하지 않았다.

## 실제 Spark 확인 — 설치하지 않은 이유와 재시도 금지 범위

기존 승인 root helper에서 현재 node UID/boot, helper UID/spec/imageID/containerID/restart, exec 권한을 전후 대조했다. boot `740756ad-e5bb-4547-8f43-85c3dba85604`, ARM64·580.178.04·root/initial PID namespace를 확인했다. `available_filter_functions`를 상한 내에서 읽은 결과 **후보 세 함수 모두 일치 항목0개**였다. 함수 자체가 존재하지 않는다는 주장이나 실제 kprobe attach 거절 결과가 아니라, **이 loader의 exact traceable-function 계약 미충족**이다.

따라서 이 후보는 현재 Spark에 설치/활성화하지 않았다. actual BPF/perf 생성0·새 census 실행0·GPU ioctl0이다. notrace/protected 지점을 우회하거나 임의 offset을 추측하지 않았다. 기존 V6에5 hook을 추가하지 않았고 resident observer·권한·서비스·노드·driver·reset·DB/Unknown 변경0이다. 같은 함수의 attach/동일 root NVML ALL/서비스 중지를 반복하는 것을 다음 작업으로 등록하지 않는다.

이 후보를 기본 실행이나 fallback에 연결하지 않았다. 실제 현재성 확인은 위 GET/고정 root 읽기 범위다. 이전 DB149지문/Unknown1·180µCredit은 **직전 검증 이력**이며 이번에 다시 조회한 현재 DB 결과로 세지 않는다. wheel/image 재빌드/반입0·현재 제품 image도 그대로다.

## 승인된 새 수용 대상의 설계 경계

새 namespace/DB/tenant를 만드는 것만으로는 위험 분리가 되지 않는다. 실제 대상 생성 전에 다음 세 영역을 따로 확정한다. 이것은 승인 재요청 목록이 아니라 구현·시험해야 할 분리 조건이다.

- 물리: 현재 두 노드의 GPU UUID/node/boot와 원래 실행 가능한 제어자를 열거하고, 새 대상과의 공유·기존 실행 재진입을 차단한다. Pod 부재·요청량0·새 boot 단독으로 과거 반환을 발행하지 않는다. 기존 boot의 원문을 새 boot에 재결속하지 않는다.
- 제어/저장: 원래 pilot DB·PVC·원문/등록/키 계보는 보존한다. 기존 worker/source/자격이 새 namespace/실행 scope를 제어하지 못하게 하고, 새 실행은 원래 allocator·deadline/end/fence·S1/내구 원문/head/ACK/current의 전향적 생성 경로를 사용한다. 미확정인 현재 보존 범위를 새 tenant나 수동 label로 채우지 않는다.
- 예산: 기존 Unknown180과 그 예산/불변 이력은 원래 DB에 남는다. 새 독립 수용의 시험 예산은 명시적으로 별도 조달/기록하며 기존 hold를 해제/환급하거나 새 설치로 제품 tenant의 uncertain 검사를 우회하지 않는다. 수용용 별도 설치를 기존 사용자의 예산 복구로 표시하지 않는다. 새 설치에서도 기존 중앙 usage/release·원장·Credit 구현만 사용한다.

workstation1에는 제품/DB·Rancher·Longhorn 영향이 있으므로 양 노드 일괄 drain/재부팅을 이 승인 방향에 암묵적으로 포함하지 않는다. 현재는 새 실행 대상/DB/PVC/자격을 생성하지 않았다. 이 분리와 GB10 독립 증거 적격성이 준비되지 않은 상태에서 새 LWS를 먼저 실행해 Unknown을 하나 더 만들지 않는다.

## 시험과 다음 개발/시험

고정 source4035의 관련7파일 **321수집/321실행/321통과**, 신규104/기존217·963phase·JUnit245.241초·실패/오류/skip0·기존 Starlette 경고2다. 원래 pytest/driver exit0·전후 source 일치·새 /tmp PostgreSQL fixture teardown 성공/pidfile0이다. 보존35DB 접촉0·전체 프로젝트 수집/실행0이다. 초기 candidate95는 합산0이다. 최초 runner는 `-I`에서 저장소 `scripts` 경로를 빠뜨려269수집/실행0·수집 오류2/exit2였고, 원래 기록을 보존한 새 runner에서 경로만 보정했다. 제품 gate를 바꿔 시험을 통과시키지 않았다.

새104는 원래 순회 양성·NULL first의 비권위·상한·누락/재귀/중복/셀 순환·오류 포인터/읽기/포화·strict projection·주소 비노출·전체 부분 설치 정리·현재성/link/miss·단회 sample·실제 로컬 thread/fork·새 map 재시작 모델·기존 probe 재사용과 실패 정리 시험이다. 기존217은 RM/driver/UVM/physical fact/release sources 회귀다. 합성 syscall/bytecode와 로컬 PG/mTLS 시험이지 native kernel verifier 통과나 실제 GPU 수용이 아니다. Ruff/mypy2모듈 통과다.

감사 `/tmp/gp-rm-locked-fixed.XfgDkmF7/audit-result.json` SHA `79ca14185f13a0583096b212b36cb36bb7479e4ecc040fabbdbd6329317f8dc7`·raw1478/초기실패13/중간5 참조·직전81와 도구161 보존이다. SQL001..064·uv.lock·기존 evidence/physical gate·원본11/동결 자료는 수정하지 않는다.

**다음 P1-O3/R2:** 이 세 미지원 hook 후보는 실제 경로에서 제외한다. 이미 검증된 공개 wrapper 범위에서 원래 client/객체/FD-VMA·backing 계보를 관측할 수 있는 지점을 선정하고, 빠진 kernel/internal 소유자·GSP completion/독립 fence를 어떻게 완성할지 source 계약과 수집에 연결한다. 지원 지점이 아닌 함수를 목록에 추가하는 방식으로 전진하지 않는다. 동시에 위 물리/제어/예산 분리의 구체 실행 대상/전환을 확정한다. 그 뒤 동일 실제 LWS/GPU 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC를 수용한다. **GB10 반환 backend와 첫 배포판은 미완료**다.
