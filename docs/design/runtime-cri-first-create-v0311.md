# 최초 CRI 호출 인증과 원래 factory 연결

2026-10-05 KST, 개발 v0.311, 기준 `350f002`, DB schema062.
[검증 기록](../evidence/runtime-cri-first-create-v0311-2026-10-05.json)은 로컬 kernel/IPC와 fixture 권위 및 actual 설치를 구분한다.
기존 manager handoff·OCI/factory·중앙 권한·signed bootstrap/journal을 재사용하며 새 권위/store/key/회계/SQL/console을 만들지 않는다.

## 최초 생성의 인증 순서

기존 `CRIShimAuthorizer`는 이미 있는 원래 journal과 중앙 reader를 필요로 한다. 이를 최초 생성의 resolver에 곧바로
사용하면 journal 생성 전에 kernel caller를 검증할 수 없다. `CRIFirstCreateAuthorizer`는 이 첫 단계만 연결한다.
원래 manager는 **Task.Create 전에** 기존 `ManagedShimEndpoint.scope()`에 진입하고, 승인된 zero-spec intent target·
원래 bundle/pin·같은 creation lease·typed CRI/중앙 remote·승인 caller ELF/argv prefix·handoff/factory를 공급한다.
constructor는 OCI/claim/journal을 만들지 않는다. client argv/부모/label로 이 입력을 발견하거나 채택하지 않는다.

첫 호출은 closed Create routing과 container/root/bundle/pid-file/log/options를 기존 `CRIInvocation`의 같은 검사로 확인한다.
accepted socket의 **SO_PEERPIDFD**와 원래 shim PID object를 함께 유지하고 실제 직접 자식·UID/GID·ELF·boot·cgroup·
namespace·전체 argv를 검사한다. 미지원/거절 kernel에는 숫자 PID fallback이 없다. 이 검사 전에 OCI hardening·claim/
임의 resolver를 호출하지 않는다. interpreter ELF/argv는 코드 provenance나 GPU 권위가 아니므로 설치 소유의 승인된
immutable launcher/image와 cooperating node root가 여전히 필요하다.

원래 creation lease 아래 기존 `create_cri_node` → handoff → `create_node`만 호출한다. 첫 생성에 임의 resolver callback을
호출하지 않으며 current provider와 중앙 NewAdmission은 기존 factory가 원래 claim 전에 검사한다. `CRICallerScope`는
원래 두 kernel handle과 현재 manager policy/origin을 재검사하는 process-local held guard다. 생성 함수의 current I/O
전후와 중앙 조회 뒤에도 이를 검사하여 종료/교체·policy 변경·close를 claim 전에 거절한다. truthy callback/JSON flag/
직렬화된 token을 받지 않는다. 내부 marker는 자격이나 보안 경계의 대체물이 아니다.

factory 뒤에는 같은 handler/중앙 reader·retained original_shim으로 기존 `CRIShimAuthorizer`에 연결한다. 첫 호출 동안
원래 creation lease와 caller handles를 native 효과/응답 검증까지 유지하며 journal lease·현재 permission/ownership/
allocation/head/deadline/device/fence·Known/Unresolved는 그대로다. 인증/최초 custody가 allocation bit를 만들지 않는다.
이후 호출은 생성 함수를 반복하지 않고 원래 handler와 기존 인증기를 사용한다. 첫 origin scope 종료 이후에도
retained PID object/중앙 검사가 필요하며 새로운 shim을 발견하지 않는다. manager는 drain 후 authorizer/node 수명을 관리한다.

## 실패·경쟁·재시작

인증 실패/잘못된 routing은 원래 config mode/inode/timestamps·claim/journal을 변경하지 않는다. 한 번 factory에 들어간
첫 handoff의 불확실성을 다른 최초 생성으로 재시도하지 않는다. process-local started는 생성 권위/이력이 아니라 해당
handoff의 수명 제한이다. 내구 claim/bootstrap/journal과 외부 actual provider가 원래 상태 권위다.
중앙 I/O 중 caller 소멸/policy 변경은 claim 전에 닫힌다. bootstrap 뒤 상실은 원래 claim·signed bootstrap/key/이력을
보존하고 native를 호출하지 않는다. manager는 원래 receipt/복구 절차를 사용해야 하며 파일의 현재 hash를 새 원래 승인으로
채택하지 않는다. 정상 재시작은 같은 bootstrap의 original_shim을 복원하고 기존 인증기를 다시 연결한다.
API404/Pod 종료/관측 누락·timeout·첫 handoff 종료·socket/FD/ACK는 물리 반환이나 정산 증거가 아니다.

신규 `test_runtime_cri_first_create.py`43개는 real disposable Connect service가 실제 자식을 생성하고 /proc/ELF/pidfd/
SO_PEERPIDFD/IPC·원래 journal/bootstrap을 실행한다. 최초 입력/10종 caller·6종 routing 거절, 중앙 I/O 중4종 상실,
bootstrap 뒤2종 상실,32경쟁, 원래 lease 유지, closed/fork/mutated held guard, 실제 accepted child의 factory→GPU gate 거절,
동일 signed bootstrap 복원과 정상 이후 호출을 시험한다. creator/creation lease·positive 정책/current·OS/BPF/GPU는 fixture다.

초기 신규36개 실행은34통과2실패였다. policy/close가 중앙 I/O 뒤 claim으로 진행되는 결함을 factory 내부 guard로 보정했다.
다음 신규43개 call 통과/teardown 오류1은 fixture fork monkeypatch가 원래 scope teardown까지 남은 문제였으며
patch 수명을 해당 assertion으로 제한했다. guard focused3통과·기존 peer/resolve70통과와 이 초기 결과는 최종 합계에서 제외한다.
최종 관련 및 전체 수집 결과와 JUnit/source SHA는 위 검증 JSON에 기록한다. 실제 실행하지 않은 전체 통과를 주장하지 않는다.

## 최종 고정 소스 검증

관련45파일 수집/실행/통과1,713/1,713/1,713·실패/오류/건너뜀0, 신규43개 포함이다. 비중복20/13/12파일의
693/447/573개가 host terminal exit0·경고각2로 끝났다. 전체341파일8,157는 수집만이다. 최초 제한 하위 프로세스 실행의
실패/오류와 비교 진단은 보존했고 같은 고정 소스를 다른 새 /tmp host fixture에서 검증했다. 초기/focused 수는 최종에 더하지 않는다.
fresh offline console27/product module7/wheel7/dependency31·별도 wheel-only14module/549payload, Ruff/format6·mypy5 통과다.
wheel verifier의 첫 Python 선택 오류는 별도로 기록하고 실패한 기존 venv를 fresh로 다시 표시하지 않았다.
보호63/원본11/동결45/capture/raw·unrelated package bytes 보존, 최종 pytest/새 /tmp PG 잔여0·보존35DB 기동/migrate0이다.

## 설치 계약과 남은 실제 수용

원래 manager가 original endpoint scope 안에서 위 constructor를 공급하고 기존 `CRIOwner`에
`resolve_handler=first.resolve_handler, authorize=first`를 연결한다. 표준 BinaryName은 기존 client receipt/소켓을 사용한다.
이는 설치 소유 API 계약이지 이번에 containerd/host unit/manager hook을 설치한 증거가 아니다.
upstream Create 중에 Connect하면 기다리는 map lock과 순환 대기가 생길 수 있으므로 pre-Create origin 공급 조건은 유지한다.
이는 [containerd v2.2.3 원래 서비스 코드](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/cmd/containerd-shim-runc-v2/task/service.go)에
근거한 순서 제약이다. 이번 최초 factory/현재성 재검사에는 추가 Connect가 없으며 fixture에서도 원래1회만 유지된다.

이번 actual pilot 접촉/변경·host/런타임/helper/GPU/Secret/자격 목적지/managed DB 변경0이다. 과거 v0.310 helper 읽기를
이번 actual 실행으로 표시하지 않는다. offline 설치·로컬 accepted child의 factory 연결은 actual sole creator/독점 allocation/
fence·사용자 GPU/반환·같은 LWS 비영 정산 수용이 아니다. 실제 pilot image v0.244와 개발 v0.311 증거 수준은 다르다.
보존35DB를 시작/migrate하지 않고 SQL001..062·uv.lock·원본11·동결45·역사적 capture/raw·원래 Gap/Unknown·중앙 회계를 보존한다.

다음 P1-O3는 **actual manager의 pre-Create hook·승인 OCI/rootfs/mount/CNI 준비·독점 allocation effect/result와 원래 Open 공급·
scoped CRI 배포**다. 완료한 최초 caller 인증/중앙 연결/원래 origin이나 같은 helper metadata 진단을 반복하지 않는다.
정확한 host child/runtimeClass·원래 socket/unit·권한·product operator 자격 목적지·restart·타 workload 영향/rollback을
기존 승인에 직접 대조하며 동일 승인은 반복 요청하지 않는다. source ingest bearer를 제품 운영자 자격으로 사용하지 않는다.
이후 실제 GPU/우회/기한·단절/재시작·전체 generation/thread/FD/context/DMA 반환·같은 LWS 비영 정산·지원 다중 노드·
진척/ETA/중지/drain → 동일 offline P2 API/CLI/worker 공식 여정 → P3 장애/upgrade/배포/복구/RPO/RTO·고정 전체 RC가 필요하다.
첫 팀 배포판은 아직 미완료이며 rendering/합성 수용으로 낮추거나 선택 UI·HA·부가 기능을 추가하지 않는다.
