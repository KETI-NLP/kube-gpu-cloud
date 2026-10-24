# 원래 client 생성 신원에서 지연 worker까지의 수집 bytecode

2026-10-24 · v0.829 후속 / schema064 · 기준 `509172e84633768cd2ac8f4271d13413f90d0b40`.
[검증](../evidence/rm-client-retirement-bytecode-2026-10-24.json) · [이전 해석 계약](rm-client-retirement-candidate.md) · [현재 상태](status.md).

## 구현한 범위

[생성기](../../packages/agent/src/gpu_platform_agent/rm_client_retirement_program.py)는 공개 `serverAllocClient`·`serverFreeResourceTree`의 entry/return 네 프로그램을 생성한다. **비장착 ARM64 bytecode 후보**다. loader·실제 map/FD 생성·probe 등록·arm/sample·S1 accepted profile·새 wire·독립 반환 backend를 추가하지 않았다. 공개 소스의 ABI를 바탕으로 했지만 이번에 C ABI를 컴파일하거나 loaded module/커널 verifier를 검증하지 않았다. 이 코드를 바로 실제 노드에 장착할 수 있다는 수용 기록이 아니다.

기존 native scope stamp·epoch·admission/seal·원래 active ordinal/generation과 Root 요청 분류를 재사용한다. 생성 시 원래 요청 resource까지 대조하고, 성공 반환의 client/resource 일치를 검사한다. 비공개 map에 원래 `(server, client)`와 birth/Root ordinal·native generation을 NOEXIST로 결속한다. 지연 free는 같은 PID/cgroup을 요구하지 않고 **원래 보유한 키에 일치하는 Root target**만 선택한다. 사후 census나 숫자 handle만으로 새 신원을 채우지 않는다.

다음 여섯 map shape는 생성기의 고정 계약이며 실제로 생성한 map 수가 아니다.

| 용도 | key/value byte | 상한 |
| --- | --- | --- |
| count·독립 clock·foreign in-flight | 4/32 | 1 |
| worker/kind별 깊이 | 16/8 | 128 |
| worker/kind/depth별 원래 인수 frame | 24/80 | 1024 |
| namespace별 원래 Root/client 신원 | 24/16 | 128 |
| 공개 birth 행 | 4/24 | 64 |
| 공개 free 시도 행 | 4/48 | 128 |

client/server/parameter 주소와 handle은 private map에만 남긴다. 공개 행은 원래 ordinal·요청 flag/state·자체 clock·status만 보존한다. return에서는 x1 등을 원래 인수라고 해석하지 않고 entry frame의 parameter를 사용한다. target·세 제한 flag·freeFlags는 재확인하고, INOUT인 freeState는 entry 값을 보존하되 반환 시 변경을 허용한다. register와 parameter의 두 status는 별도다. 반환이 없으면 기존 해석기의 None/pending이며0으로 채우지 않는다. 새 clock은 최대384이며 native/Root/GSP clock과 숫자로 join하지 않는다.

## 누락·경쟁·재사용 경계

중첩 미선택 free에도 zero frame을 남겨 그 반환이 바깥 선택 호출을 완료하지 못하게 한다. 깊이 최대8·상한·공개 행 phase·깊이 변경에는 bounded/CAS/NOEXIST 검사를 적용하며 실패는 원래 native의 sticky error에 남긴다. 동일 worker의 중첩과 서로 다른 worker의 겹치는 시도는 각각 원래 행으로 남긴다. CPU VM의 callback interleaving 시험이며 실제 커널 병렬 실행·miss0 수용은 아니다.

전체 트리의 두 status가0이어도 원래 client binding을 삭제하거나 대체하지 않는다. 퇴역의 독립 근거가 없기 때문이다. 선택 밖 `serverAllocClient`도 private entry/return을 짝지어 **기존 키 재사용을 감지할 뿐, 그 client를 채택하거나 공개 birth로 내보내지 않는다**. foreign 생성이 진행 중이면 네 번째 counter가 비영이며, 기존 decoder가 요구하는 sealed reserved0을 만족하지 못한다. 정상 완료 시0으로 돌아가지만 원래 키와 충돌하면 sticky error와 미완료 상태를 보존한다. 범위 밖 생성 반환이 유실된 상태를 정상 빈 snapshot으로 보정하지 않는다.

비장착 후보에는 map 소유권/재개 loader가 아직 없다. 미래 loader는 새 소유 map과 같은 native/owner/thread/boot/map-ID를 고정하고 단회 읽기·부분 설치 실패의 자기 FD 정리·fork/restart/권한 상실을 검사해야 한다. 단순히 이 함수에 과거 FD를 다시 넘기는 방식은 지원하는 복구 절차가 아니다. 미선택/읽을 수 없는 free prefix도 신원이나 성공을 만들지 않는다. 이런 누락은 완전한 물리 증거로 취급할 수 없다.

새 출력3frame은 기존 로컬 후보와 같은7744byte다. 시험에서는 합성 Root31과 생성 bytecode 출력3을 함께 해석해 계약을 대조했으며 실제 같은 실행의 원문이라고 주장하지 않는다. 실제 통합은 **기존 VMA/context39를 그대로 보존한39+3=42frame/명목366736byte**여야 한다. 현재34 후보·역사 Raw·기존 source에 사후 행을 붙이거나 relabel하지 않았다. firmware completion·backing/alias·native reference 퇴역·physical/fence·회계 권위는 여전히 false/미해결이다. 중앙 usage/release·원장·Credit·SQL은 변경하지 않았다.

## 실제 실행한 시험과 검토

[신규 bytecode VM 시험](../../tests/test_rm_client_retirement_program.py)72사례와 기존 해석기/Root/close/native/task/VMA/context 등 **14전체파일540수집·540실행·540통과**를 최종 동일4240파일 SHA에서 확인했다. setup/call/teardown1620phase·JUnit 합88.300초·pytest/driver exit0·실패/오류/skip0·기존 경고2다. VM은 생성된 명령·helper/map/CAS를 실행하며 별도 Python 상태 모형의 양성만 검사한 것이 아니다. 공통 VM에는 새16/24byte private key 지원을 추가했다.

다른 worker/cgroup·중첩 미선택/선택·교차 worker 겹침·단계 flag와 두 status·실패 birth·foreign 키 재사용·INOUT 변화·선택/공개/CAS 중 경쟁·읽기/삽입/삭제/상한·native 신원 변화·반환 누락·seal 뒤 호출·새 빈 map의 옛 handle 거절·CFG/FD 계약을 시험했다. 새 빈 map 시험은 CPU fixture이지 실제 sensor/source 복구가 아니다. 기존 해석기의 cold Python 시험 역시 합성 원문 해석이다.

초기41사례는28실패/13통과였다. entry 프로그램의 불필요한 return-only CFG block을 제거하고, 기존 native context를 준비하지 않은 fixture와 예외 클래스 기대를 보정했다. 다음41의 깊이 주입1실패는 시험이 다른 worker를 사용하던 점을 고쳐 같은 worker 상한을 실제로 주입했다. 이후58/67과 첫535 통과는 최종 수에 가산하지 않았다. 추가 검토에서 같은 native 창이라도 다른 요청 resource를 선택하는 로컬 결함을 별도 재현하고, 원래 요청 대조와 신규5사례를 보강해 최종540을 다시 실행했다. 이 과정은 새 후보의 로컬 개발 결과이며 실제 pilot 사고가 아니다.

Ruff/format3파일·mypy1모듈·diff의 최종4검사가 통과했다. 공개 archive/module SHA와 archive 내 소스4개·정의 symbol3개도 다시 대조했지만 실제 loaded/probe/ABI 수용은 아니다. 감사 `/tmp/gp-client-program.XK8Of9Po/audit-result.json` SHA256 `6421e612fa6b7e4c69cec143650e9480859f8c23806cc3681e444fd3d3b8a308`/56참조가 각 단계의 원래 collection/phase/JUnit/exit/전후 SHA와 재현·공개 입력을 결속한다. `/tmp` 보관을 영구 외부 backup/RPO 수용으로 올리지 않는다.

전체 프로젝트 수집/전수·이번 실제 cluster/host/BPF/GPU/source/DB 작업·wheel/capsule/설치/중앙 image/CAS·완료62 반복은 모두0이다. 실제 설치 prefix3d7913d9/중앙9b591ea4에 이 후보나 직전 currentness 보정이 있다고 표시하지 않는다. SQL001..064·uv.lock·원본11·동결 자료·역사 Raw/Gap·35DB는 보존했다.

## 다음 필수 개발·시험

**P1-O3/R2:** 먼저 공개/compiled ABI와 실제 대상의 loaded/probe 적합성, 새 소유 map/FD·단회 seal/read·부분 실패/재시작을 갖춘 collector wrapper를 구현·검증한다. 현재 기존39-frame 수집·S1/Raw COMMIT/archive/headACK/유실·재전송/current와 새3frame을 전향적으로 통합하고, 같은 원래 사용자/source/epoch/holder 실행창에서 검증해야 한다. 새 두 함수의 node-global entry/return4link·private foreign 호출 추적 효과는 기존 단회62 승인과 구분하며 현재 대상·권한·영향을 대조한다. 완료62/reset/미지원ALL을 반복하지 않는다.

그 다음 target별 deferred free/GSP 요청·응답·consumer와 독립 allocation/backing/공유·위임/FD-VMA/end/fence 적격성, 기존 중앙의 실제 비영GPU 정산·다중노드/진척·ETA/stop/drain을 수용한다. 동일P2 공식 offline/TLS/분리 DB 역할/API·CLI·worker 사용자여정/복구와 P3 동시/in-flight·공동 민감 복구/RPO-RTO·최종 안정 source 전수/RC도 필수다. API404/Pod 종료/관측 부재/fixture/호출0을 물리 반환으로 승격하거나 Unknown/Credit/slot을 timeout·SQL·새 tenant로 우회하지 않는다. **첫 배포판은 미완료**다.
