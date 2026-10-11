# 실제 LWS Create·CPU 수량 대응과 원래 member 연결 — v0.575

기준 `a9bd3e5` / schema062. [직전 namespace 보정](user-serving-webhook-namespace-preflight-v0574.md)을 유지한다. 실제 제품 image523·host source570/payload706·source13/4와 새 개발575를 구분한다. 새 CPU 비교 보정은 제품에 아직 설치하지 않았다. 관련 실제·로컬 결과는 [증거](../evidence/user-serving-actual-create-cpu-projection-v0575-2026-10-12.json)에 기록한다. 첫 배포판/실제 GPU·적격 반환·비영 정산은 미완료다.

## 같은 승인 pilot에서 실제 진행한 단계

현재 cluster/node UID·boot/helper·제품4 Deployment UID/full spec/Ready1·Secret UID/data hash·API/DB Pod UID를 다시 확인했다. 기존 실행 namespace의 webhook 표지는 유지했고 새 RBAC/namespace/scope/키/회전/DB migration/보존35DB 접촉0이다.

기존 배포는 Stopped4이며 원래 Create Cancelled1 이력을 보존한다. 같은 사용자·프로젝트·Ready scope3의 공식 API로 새 Draft `92406351-09d3-45b1-8cc7-f41553574e29`를 만들었다. 최초 private 도구의 정책 메서드 오기는 create intent 전에 거절됐다. 이어 생성한 Draft를 유지했으며 이전 배포의 profile ID 재사용은 기존 불변 배포 귀속에 의해 거절됐다. 새 배포별 profile `d58bdc8b-309f-4550-98fb-c8f17ab355a8` generation1을 같은 runtime/노드/scope에 공식 등록하고 dependency-check를 수용했다. 새로운 실행 권위나 Unknown 우회용 프로젝트/scope가 아니다. 실패·원래 intent와 응답은 모두 보존한다.

양 노드에서 최신 설치의 ELF·driver/GPU mapping·현재 인프라·kubelet 자원/보안/DNS/mount·source TLS current와 원래 defaults/drop-in 부재를 RO helper로 확인했다. 기존 unstarted native-root는 fresh FD로 원래 pin/0700/빈 상태를 독립 검증했다. 과거 native owner/닫힌 FD를 채택하거나 root를 삭제/재생성하지 않았다.

같은 승인 격리 system namespace의 CPU holder2/egress policy2에서 fresh original actor/cgroup view/PID1 manager/primary stream·peer pidfd/old kubelet pidfd·private credential FD를 유지했다. 각 native TLS SSR·SSAR22(허용8/거절14)·지정 GET5·current poll과 예약 전 template/route plan을 수용했다. 기존 native13/hostPID/AppArmor Unconfined·RO host root·RW exact platform parent/kubelet config mount 범위 그대로다. 광역 RKE2/containerd/NVIDIA restart·새 host observer/권한0이다.

새 group `b522e6e5-6d6d-45d6-ba62-5eafbe41a030`의 실제 reserve→prepare→자체 정책 UID/RV/spec CAS→route 등록→사용자 start 의향을 수용했다. 기존 worker가 Create를 발행한 뒤 CommandUnknown을 기록했다. 중앙은 ExecutionUnknown4/group Unknown/LWS UID null이며 start 요청은 실행 완료가 아니다. 현재 GET에서는 실제 LWS UID `bd542f2e-9252-43e7-bd52-1cc7280b2af0`와 양 노드에 scheduled된 Pending Pod UID2가 확인된다. 이 UID를 새 admission/원래 owner 또는 물리 반환으로 채택하지 않았다. 실제 submitted-member bind/checked activation/signal/fresh handoff/whole/SELF/native GPU0이다.

## 실제 확인한 CPU 직렬화 불일치와 보정

기존 worker는 원래 manifest의 부분 대응을 문자열/타입으로 비교했다. 기존 원문 hash와 동일한 역사적 manifest를 현재 LWS GET과 비교하면 **leader/worker requests·limits CPU 네 필드만** `1000m` 대 `1`로 다르다. 원래 CREATE의 HTTP status/예외 상세는 worker가 보존하지 않았으므로 당시 예외가 정확히 어느 응답에서 발생했는지는 확정하지 않는다. 다만 현재 실제 객체가 기존 비교에서 거절되고 보정 비교에서는 일치함은 직접 검증했다. 양성 current GET 때문에 dry-run POST도 하지 않았다. 역사적 compilation 시각은 이 대응 진단뿐이며 만료 실행의 현재 admission 권위가 아니다.

기존 `quantity` 파서로 **명시적인 container CPU requests/limits만** 수량을 비교한다. 64-byte/지수18 한도를 그대로 쓰고 Decimal 128자리 context에서 정확히 비교하므로 근접한 다른 양도 반올림으로 수용하지 않는다. memory/GPU/명령/env/hash/UID/역할/security/isolation·다른 문자열·타입·리스트 길이는 기존 검사를 유지한다. generic `projected`는 변경하지 않는다. 응답/manifest를 수정하지 않고 사본에서 CPU 표기만 원래 값으로 대응시킨다. 원래 signed manifest/hash와 불변 이력은 바꾸지 않는다.

LWS Create receipt와 LWS/실제 engine graph reader가 같은 명시적 비교를 재사용한다. 수량 대응은 객체 일치일 뿐 launch/allocation/fence/GPU 수용/usage·release·원장·Credit 권위가 아니다. 서버 current 권한/CAS/멱등성·원자 회계·감사는 변경0이다. 기존 Unknown 명령을 Done으로 바꾸거나 현재 GET을 정산 증거로 사용하지 않는다.

`scripts/runtime_first_kubelet.py`의 `submitted_members`는 실제 DTO의 `binding.ranks`와 `binding.user_runtime.nodes`를 대조해 이미 관측한 Pod name/UID 및 독립 boot ID만 기존 selector로 옮긴다. 존재하지 않는 `binding.nodes`를 참조하지 않는다. Submitted/LWS UID·두 rank/node/namespace/역할/scheduled Pod의 일관성을 검사하되 Ready/GPU를 추정하지 않는다. 중앙 current/full graph resolution은 원래 driver가 재검사한다. 실제 이번 group은 Unknown이어서 이 변환을 actual bind로 수용하지 않았다.

trusted live caller는 start 전에 실패해 `driver.fresh`가 없어도 같은 원래 frame에서 실제 current pidfd를 열어 기존 `driver.restore(current_handle)`에 전달하도록 연결했다. 새 discovery owner/원격 metadata를 권위로 승격하지 않는다. 관련 로컬 실패/interrupt 시험은 TEST transition/manager 양성과 실제 자기 pidfd 수명을 구분한다.

## 중지·정리와 현재 Unknown 보존

호스트 전환 전에 중단됐으므로 원래 frame2는 poll 후 정상 close/FD 종료/cgroup namespace 복원/private 자격 leaf 제거/exit0을 확인했다. 독립 helper는 원래 kubelet/defaults·drop-in 부재·root pin/빈 상태를 재확인했다. 이번 CPU holder2/CPU egress policy2만 원래 UID/RV/spec로 정리했다. 이것은 별도 사용자 실행의 Unknown 해제를 뜻하지 않으며 CPU 정리를 사용자 정산 완료에 종속시키지도 않는다.

실제 사용자 LWS·Pending Pod2·자체 admission policy UID `96898fdf-5b12-4fa9-9973-411831aa8421`·namespace 표지·원문/키/route plan/root·중앙 이력은 보존했다. gp_api native verify-full TLS REPEATABLE READ READ ONLY 최종 집계는 Create Unknown1/Cancelled1, reservation Unknown1/Released3, credit hold Unknown1/Released3이다. coordinator/companion 상태를 동일하다고 가정한 초기 READ ONLY assertion 실패를 보존한다. 실제 Unknown은 남아 있으며 임의 SQL·timeout 해제/환불0이다. authority session/fact·usage interval·ledger0이다. Released3을 새 실제 GPU의 물리 반환이나 Unknown 정산으로 해석하지 않는다.

## 시험과 다음 개발·실제 시험

새 /tmp PostgreSQL만 사용한다. 최종 관련18파일 **663 수집/실행/통과**(신규76·JUnit 1175.872초·동일 source/collection-JUnit exact·fail/error/skip0·경고2), 전체580파일 **16,673 수집만/전수 실행0**이다. 집중55·소스 변경 전396/659 통과·sandbox 부분117 통과/PG setup 오류2와 직접 순수 단위65/42는 모두 보존/별도 기록하며 최종 합산0이다. 자체 /tmp PG 종료·기존source1531 중8파일 외 불변·신규TEST2의 현재source1533·SQL001..062/uv.lock·원본11/frozen45·서명 이력·native70·직전43증거/private7212와 설치570 원문을 확인했다.

**P1-O3 다음은 새 Draft 반복이 아니라 이 실제 Unknown의 공식 복구다.** 기존 발행 command/lease·compiled manifest/hash/route·현재 권한/CAS·두 번의 독립 current object UID/내용을 대조해 cleanup용 LWS UID receipt를 원래 journal/감사에 연결하는 계약·API/CLI/worker·응답 유실/경쟁/재시작 시험을 구현한다. 객체 UID 확인과 Unknown accounting/적격 물리 반환을 분리하고 Unknown command/예약/hold 이력을 보존한다. DB 수동 bind나 private driver로 Done/정산을 만들지 않는다. 새 프로젝트/source/epoch로 과거 누락을 소급 증명하거나 다음 예약으로 우회하지 않는다.

이어 보정을 같은 설치의 공식 offline 제품 image로 공급하고 해당 UID의 조건부 중지/정리·독립 allocation/fence/raw/headACK/재전송/current 및 적격 반환·기존 중앙 비영 정산을 수용한다. 현재성/권위 조건을 만족한 이후에만 새 실제 실행의 member bind→checked/fresh/whole/GPU와 다중 노드 학습·추론을 재개한다. CUDA4byte/Pod Pending은 완결이 아니다. 그 뒤 같은 설치 P2 공식 사용자/자격/복구→P3 지원 범위·운영/RC·최종 전수다. 같은 승인 범위 재질의/선택 기능 확대0이다.
