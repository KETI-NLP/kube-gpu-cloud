# 사용자 LWS 실행의 Create Start guard와 복구 분리

2026-10-04 KST, 기준 `dab361b`, 증분 v0.279다. [검증 기록](../evidence/scoped-runtime-guard-v0279-2026-10-04.json),
[최신 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)을 함께 본다.
P1-O3의 실제 producer 연결을 위해 전용 runtime provider의 호출 경계를 구현했다.
기존 LWS binding·allocation 원문 해시를 사용하며 새로운 회계기·중앙 권위·실행 자격을 만들지 않는다.
**로컬 주입 port 구현이며 실제 native handler·독립 기한 controller·물리 반환 witness는 아직 연결되지 않았다.**
기존 API/worker가 이 guard를 호출하거나 노드에 설치한 것으로 표시하지 않는다.

## 선택한 구현 경계

`gpu_platform_agent.scoped_runtime_guard`의 `RuntimeTarget.from_group`은 신뢰된 현재 사용자 group row에서
기존 `WorkloadBinding`과 group/attempt·deadline/start_before·cluster/namespace/scope·queue·전체 node rank를
대조한다. 정확한 allocation ID/generation·Pod UID·container ID·boot·OCI spec SHA와 기존 allocation 원문 SHA를
같은 target 해시에 고정한다. 지원 범위는 기존 두 rank 사용자 LWS이며 새로운 청구 시작점은 정의하지 않는다.
allocation 원문 SHA는 기존 identity/resources/device 목록의 연결점이지 실제 할당을 창작하는 값이 아니다.

입력 model을 JSON 왕복으로 분리·재검증하여 frozen model 안의 중첩 dict나 unvalidated `model_copy`로 인한
호출 중 metadata 변경을 막는다. 공개 결과에는 target SHA·operation·native exit code만 남기며 binding의
secret 참조/임의 metadata는 내보내지 않는다. guard/provider/native 실패는 고정 allowlist 코드만 반환한다.

`invoke`는 명시한 provider lease와 native adapter가 없으면 호출을 거절한다. request body·관측 ACK·서명·fixture가
이 backend를 제공하거나 권한을 활성화하지 않는다. executable CLI·자동 등록·host daemon·기본 live 구현은 없다.
실제 backend를 연결하기 전에는 실행 가능한 노드 fence 또는 deadline source가 아니다.

## 호출과 내구 이력

새 Create와 Start에는 lease 아래의 현재 권한·정확한 소유 target·cluster/node/boot·allocation·source·독립
deadline controller·launch fence 상태가 모두 필요하다. 원래 binding의 issued/expiry/deadline과 group start_before를
검사하고 intent 내구 기록 뒤 native I/O 직전에 시간과 현재성을 다시 확인한다. 자체 clock regression도 거절한다.
Create가 성공했다는 이유로 이후 Start의 source 단절·만료·fence를 생략하지 않는다.

provider의 기존 journal에서 `lookup→intent durable commit→native once→finish commit`을 수행하도록 port를
고정했다. lease는 native effect/result와 철회/fence/경쟁을 직렬화하는 실제 custody를 제공해야 한다.
이번 구현은 그 journal schema나 native producer를 새로 만든 것이 아니다. 현재 적용 가능한 production 연결도 없다.
이미 Known인 결과는 현재 권한/소유를 재확인하고 재실행 없이 반환한다. Unresolved·timeout·native/result failure는
provider reconciliation이 필요한 상태로 닫으며 부재/시간 경과로 성공 처리하거나 자동 재시도하지 않는다.

Kill/Delete는 현재 권한·exact target ownership·cluster/node identity와 같은 이력 조건을 유지한다.
다만 신규 launch 만료·source/deadline controller 부재·fence·옛 boot 자체를 복구 금지 사유로 쓰지 않는다.
이는 ownership 검사를 생략한다는 뜻이 아니다. 실제 backend가 current native root/container/generation의 소유를
증명하지 못하면 작업은 거절한다. old boot의 이름만 같은 다른 container를 삭제할 수 없다.

State는 읽기 전용이다. 같은 현재 권한/소유 범위에서 매번 native read를 수행하며 Known 결과를 캐시하거나
새 journal writable capacity를 요구하지 않는다. exit code나 State/Kill/Delete 성공을 process/GPU 반환으로 해석하지 않는다.
Run/Exec/Restore/Resume/Update/Checkpoint와 임의 argv가 포함된 operation은 이 좁은 port에서 거절한다.
필요한 추가 operation은 native backend의 안전한 semantics와 같은 현재 권한 검사가 준비되어야 한다.

모든 반환의 allocation/deadline/physical-release/settlement verified flag는 false다. 실제 source/currentness와
독립 집행·GPU 전체 반환을 증명한 다음에만 기존 allocation/release outbox·중앙 provider/usage/release·원장·Credit로
연결한다. NRI key나 이 로컬 성공 결과에서 authority fact를 합성하는 기능은 없다.

## upstream 검토와 실제 적용 조건

[NRI v0.11 default validator](https://raw.githubusercontent.com/containerd/nri/v0.11.0/plugins/default-validator/default-validator.go)는
ContainerAdjustment 검증에서 required plugin을 확인하며 전역 설정이 static Pod에도 영향을 준다고 경고한다.
[containerd v2.2.3 Start](https://raw.githubusercontent.com/containerd/containerd/v2.2.3/internal/cri/server/container_start.go)는
일반 Start와 checkpoint Restore 경로를 구분한다. 이 검토에 근거해 필수 plugin 선언 하나로 모든 시작 경로와
독립 deadline을 해결했다고 판단하지 않는다. 이는 실행 중 k3s1 바이너리의 실효 검증은 아니다.

후속 실제 producer는 전용 사용자 handler에 이 guard를 연결하고 exact native binary/root/spec·현재 할당 원문/
source head·기존 불변 journal/CAS·독립 OS deadline을 검증해야 한다. mock bool을 live 현재성으로 대체하지 않는다.
컨테이너 controller뿐 아니라 direct native launch/Start·node 복귀·source 단절·모든 generation과 열린 GPU 접근을
포함한 반환 witness가 필요하다. scope가 없는 전역 NRI 요구나 legacy advertiser→DRA 전환은 자동 채택하지 않는다.
설치 diff와 system/static Pod 영향·지속성·rollback을 기존 격리 pilot 승인과 대조한 뒤 실제 수용한다.
준비되지 않은 포괄 승인이나 이미 승인된 읽기/ACK/설치를 다시 요청·반복하지 않는다.

## 실제 시험과 남은 작업

신규82·최종7파일 수집/실행/통과187/187/187·19.91초·exit0·실패/오류/건너뜀0·경고2다.
전체6,369는1.61초 수집만이며 focused68·중간181/183/185/187을 더하지 않는다. 초기 관련 실행은 새 fixture의
PostgreSQL 기동 제한으로181통과/설정 오류2였고, 종료를 확인한 뒤 필요한 socket 범위에서 새 `/tmp` fixture로 실행했다.
fixture traceback/아직 생성 전 JUnit 조회 오류는 별도 진단이며 통과 수에 넣지 않는다.
최종 종료 뒤 해당 pytest와 새 `/tmp` fixture PostgreSQL process0을 확인했다.
Ruff/format2·mypy1을 통과했다. 실제 filesystem/SQLite fixture 재개·32개 thread 경쟁과 기존 outbox/relay/LWS compiler
시험을 수행했다. 주입한 native spy와 fixture journal의 긍정 결과는 노드 집행/독립 authority 증거가 아니다.

이번 실제 cluster/host config/socket·managed DB·source key/원래 Secret·GPU·정산 접촉/변경0이다.
개발 호스트의 `runc --version`만 조회했으며 v1.3.5다. 이는 node runc 신원 검증이나 컨테이너 실행이 아니다.
SQL/lock63·원본11·동결45·원래 capture receipt/journal·raw/key/outbox/Gap·Unknown을 보존했고 보존35DB는
시작/migrate하지 않았다. package version v0.263·actual image v0.259/schema062는 유지하며 이번 agent source는
새 모듈1개이고 actual image에는 반영하지 않았다. private proof/JUnit/수집 log는 `/tmp/gp279.Ankmju`에 보존한다.

**다음 P1-O3는 이 호출 경계를 actual native backend의 고정 binary/root/spec·기존 journal·current allocation/source
head·독립 OS deadline에 연결하는 구현과 CPU 우회/단절/재시작 시험**이다. 이어 실제 두 node의 전체 generation/GPU
반환·사용자 LWS 전체 현재성·같은 실행의 기존 비영 중앙 정산을 수용한다. 지원 GPU 다중 노드·동일 설치 P2/P3·
source 고정 전체 RC와 첫 배포판은 미완료이며 목표를 로컬 guard 수용으로 축소하지 않는다.
