# 원래 사용자 Root·reference와 기존 backing 의무 연결

2026-10-23 KST · 기준 `28ec42b` · v0.829 후속 · schema064. [검증](../evidence/original-user-backing-selection-2026-10-23.json).

P1-O3/R2-A의 직전 사용자 Root 선별에 기존 allocation/reference/backing 의무를 연결했다. 새 allocator·회계기·source·hook·권한·API·wire·SQL·물리 gate는 없다. 승인된 기존 pilot 보존/위험 분리 새 수용 방향은 유지한다. **독립 GB10 반환 backend·실제 GPU 비영 정산·첫 배포판은 미완료**다.

## 기존 원문과 의무를 재사용하는 구현

[사용자 backing 파생기](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_backings.py)는 기존 `rm_allocation_inventory.BackingObligation` 객체와 원래 reference tuple을 그대로 참조한다. [사용자 선별기](../../packages/agent/src/gpu_platform_agent/runtime_rm_user_tasks.py)는 이미 검사한 **동일 Root decode/lineage 객체**의 copied-policy `allocations`를 전달한다. native batch 객체도 원래 task lineage와 동일해야 한다. 독립 decode·이전 capture·숫자 PID/Root/object handle·FD/pointer 근접성으로 새 연결을 만들지 않는다.

호환용 legacy replay가 아니라 기존 copied-policy **정밀 replay**를 사용한다. 정책 호출 뒤 legacy 경로에는 없는 reference/의무도 이 원래 경로에는 존재할 수 있다. 새 시험에서 실제 decoder의 두 경로 차이와 정밀 descriptor의 reference generation을 대조했다. 기존 replay·Raw·native 구문·정책 수신자 미확인 이유를 바꾸거나 두 번째 원장을 만들지 않는다.

Root 모드의 `RootUserView`에 `backing_observations`, `allocation_attempts`, `native_unresolved`를 연결한다. 다른 mode의 정확한 기존 `UserView` 타입/필드는 그대로다. 선택한 native reference 또는 선택한 원래 Root/client에 연결된 origin 의무를 포함하되, **그 origin에 속한 같은 원문 replay의 모든 관측 alias**를 보존한다. 의무의 generation·reference interval·미확인 이유·관측 상한을 다시 쓰거나 단축하지 않는다.

- 자기 실행의 allocation이라도 외부/전이 alias를 제거하지 않는다. exporter의 native Free는 recipient의 의무를 없애지 않는다.
- 다른 실행에서 가져온 origin은 외부 origin 그대로다. 사용자에게 선별된 alias가 있다는 이유로 원래 allocation 소유권을 옮기지 않는다.
- cut 이전 reference/client는 각기 별도 표시한다. reference의 호출 task, 해당 client의 원래 Root 관측, 사용자 invocation 선별 여부도 분리한다. 문맥상의 Root가 사용자 `root_observations`에 포함됐다는 뜻은 아니다.
- 선택된 Root/client가 가진 의무는 reference 호출 task가 모두 비선별이어도 남긴다. 같은 TGID의 다른 관측 thread를 사용자 호출로 재분류하지 않는다.
- 모든 관측 native alias가 퇴역했어도 원래 backing 의무와 미확인 상태는 남는다. `complete_alias_history`/backing identity/physical/accounting 권위는 생성 인수로 올릴 수 없는 false다.

선별된 descriptor는 실패·reference 미성립이어도 원래 시도 객체로 남긴다. descriptor가 없는 일반 memory constructor의 기존 의무도 버리지 않는다. reference/origin이 없는 실패 호출을 놓치지 않도록 **전체 원래 native unresolved 목록**을 유지한다. 빈 선별 결과·FD/pointer presence·요청 limit·native Free는 전체 자원 부재/물리 반환/fence 증거가 아니다. 기존 import/FD 수명과 각 관측 clock domain도 별개다.

## S1·현재성·전송과 시험의 증거 수준

생산 연결은 기존 Raw COMMIT 뒤 사용자 선별 안에서 수행된다. 원래 pidfd/holder/cut의 선별 전후 재검사를 재사용하며, 도중 holder를 잃으면 새 사용자 뷰 없이 COMMIT Raw·Gap·정리를 보존한다. 이미 확정한 같은 Raw/뷰의 종료 후 재전송은 새 현재성·재실행 권위가 아니다. journal/source/서명·원래 timestamp·전송 bytes·archive/head/ACK·현재 권한/CAS·Credit/예약 경로 변경0이다.

최종 고정 스냅샷4046파일에서 관련 **302수집/302실행/302통과**(신규33/기존269)·906phase·JUnit1150.775초·실패/오류/skip0·기존 Starlette 경고2·원래 pytest/driver exit0이다. 소스 전후 동일·새 /tmp PostgreSQL fixture teardown 성공/pidfile0·전체 프로젝트 수집/실행0이다. 범위는9개 전체 TEST 파일과 별도1파일의 parametrized 함수3개/8case, 총10파일이다.

신규29는 자기/외부/전이 alias·exporter Free·모두 퇴역·각 cut·동일 PID/handle 재사용·동일 TGID의 비선별 thread·descriptor 부재/실패·0x71 route/누락 callback 거절·정밀 policy replay/descriptor·변조/다른 batch 거절·4동시 독자·새 process 재해석이다. 신규4는 두 설치 모드의 같은 COMMIT backing 양성/종료 후 알려진 뷰 재사용과 선별 직후 holder 상실 시 Raw/Gap 보존/새 뷰 없음이다. 기존 allocation/backing/inherited-policy/OS-descriptor·Root 선별·derived cut/import 수명·로컬 API/mTLS/archive·응답/ACK 유실·동시 중복·철회·keyless restart/Credit 보존을 회귀했다.

kernel/GPU/OCI/source 및 Create 전 counter0 boundary는 **TEST 합성**이다. 실제 실행은 로컬 S1/holder·DB/API/mTLS/archive·thread/새 decoder process다. 실제 클러스터/GPU/host/RBAC·제품/DB/Unknown 변경·민감 원문 반출0, wheel/image/설치/rollout0이다. 이전 DB149/Unknown180을 이번에 재조회한 것으로 표시하지 않는다. 이 뷰를 실제 allocation/fence 권위나 실제 P1/P2 수용으로 승격하지 않는다.

초기 후보는54수집/14통과/1실패/39미실행이었다. 새 합성 NVOS21/class0x71에 필요한 원래 import callback이 없어 기존 native graph decoder가 거절한 것이다. 제품 검사를 완화하지 않고 이를 거절 시험으로 고쳤으며, 별개로 적격 구문인 NVOS02 가상 등록 경로의 미확인 backing 보존을 시험했다. 실제 원문을 다른 route로 바꾸지 않는다. 중간56통과도 최종302에 합산하지 않는다.

감사 `/tmp/gp-user-backings-final.stiU8EX4/audit-result.json` SHA `187249c5248baf5304e2efc495082497e1f2694a2f08f1ee194f2e1e50a850ce`·raw647/초기11/중간116 참조·직전1185/도구161 보존을 확인했다. SQL001..064·uv.lock·원본11 hash/동결 자료·옛 signed Raw/Gap·보존35DB 변경/접촉0이다. Ruff/format4파일·mypy2모듈·요구268행/원본11hash/문서 링크 검사를 함께 수행한다.

## 다음 개발·시험과 필수 종료 조건

**다음 P1-O3/R2-A:** 같은 원래 invocation/generation의 기존 system-pages/contiguous-pages/import/SGT/DMA callback graph를 이 backing 의무와 연결한다. 원래 parent stamp·task-only/미결속 resource·외부 import/FD·지연 해제를 보존하고, 다중 resource/alias·부모 퇴역·미관측/실패·다른 capture·현재성/holder 상실·재시작을 검증한다. task나 시간만으로 원래 native invocation이 없는 resource를 allocation에 채워 넣지 않는다. 완료 Root/backing 선별을 다시 다음 작업으로 반복하지 않는다.

독립 backing identity/전체 FD-VMA·GSP completion/end/fence와 승인된 대상의 물리/제어/예산 분리는 여전히 필요하다. 새 실제 관측이 필요하면 현재 node/boot/driver·원래 승인과 hook/host 영향을 대조하며 미지원 지점을 다시 시도하지 않는다. 전향적 원래 source/S1/current·내구 Raw/archive/headACK→동일 실제 사용자 GPU/LWS 비영 중앙 정산·지원 다중노드/P2 live→P3 운영 공동 복구/동시·in-flight·최종 전체 회귀/runbook/RC 순서다. 부분 RM-only 승격·과거 Gap 소급 증명·새 tenant/SQL Unknown 우회·완료 서비스 중지/ALL/방향 재승인 반복은 하지 않는다.
