# P1-O3/R2-A — 공식 관측 준비 v2와 반환 준비 v3의 선행조건 분리

2026-10-22 / 기준 `c8eca07` / 개발 v0.829 후속 / schema062.
[현재 상태](status.md) · [검증](../evidence/first-observation-preflight-2026-10-22.json).

## 실제 코드에서 확인한 순환 조건

기존 host execution에는 infrastructure 관측용 v2와 driver/독립 release source를 함께 설치하는
v3가 이미 있다. member compiler도 이 둘을 구분하고 v2의 driver/release_sources 필드를 거절한다.
그러나 공식 native startup은 prepared template의 execution 부분만 `probe_execution()`에 넘겼고,
이 함수는 언제나 driver와 NVML ALL을 요구했다. 정상 v2에는 driver가 없어 KeyError가 발생했다.
새 실행/driver/권위 profile을 추가하지 않고 기존 정책 분리를 공식 startup에도 적용한다.

생산 script2개를 변경했다. `probe_template()`가 원래 `prepare_template()`로 전체 독립 입력을
다시 검증·분리하고 GPUMap scope를 expected cluster/node/boot와 대조한다. future member의 node/boot는
예약 뒤 결속되므로 아직 없는 resource-plan key를 요구하지 않는다. 현재 callback도 처리 전후 재검사한다.

- 명시 v2: 기존 GSP origin/target 관측과 Root-Free history 선택을 요구하고 기존 readonly GSP/V6
  compatibility만 검사한다. 새 readonly 결과 tag `gpu-platform-first-observation-readability/v1`은
  보고 구분용일 뿐 새 실행 모드가 아니다. Begin/Ready·source 인증·native 실행·quiescence·물리/회계 권한은 false다.
- 명시 v3: 기존 driver의 정확한 ALL preflight를 계속 요구한다. ALL 실패를 잡아 v2로 전환하는
  fallback은 없다. RM diagnostic을 physical로 승격하거나 compute/graphics/MPS를 합치지 않는다.

전체 compiler가 v2의 driver/release_sources 혼합, 잘못된 opaque/runtime/namespace/permission/source
입력을 먼저 거절한다. 이는 독립 작성 계약이지 실제 멤버 권한 수용이 아니다. 실제 사용자/Pod/CRI/
OCI/current/원래 claim·root·host FD/VMA·source/S1의 기동 검사는 이후에도 그대로 수행한다.
`probe_execution()`의 기존 low-level probe/isolated child/오류 분류/ABI/ALL mode3·CHILD bytecode와
capture compatibility 본문 AST를 기준과 대조했다. 기존 v3의 반환·정산 조건은 변경하지 않았다.

## 로컬 검증과 보존한 실패

고정 source2103의 **관련7파일245 수집·실행·통과(신규27/기존218)·735 phase·실패/오류/skip0·
경고2·원래 pytest/driver exit0·33.35초·정적4/exit0**다. 전체 정책 재검사·scope/혼합 입력·current 철회·
관측 오류·v3 ALL 필수/실패 비전환·16경쟁 readonly·새 결과의 비권위·공식 frame의 전체 template 전달과
기존 real local exec/FD·bootstrap·source 설치 경계를 검사했다. 첫 v2 KeyError/구형 호출 기대의2실패는 보존한다.

첫 후보235통과/10실패에서는 새 코드가 아직 없는 future node/boot를 읽던 오사용과 구형 TEST 호출
기대를 발견했다. 다음243통과/2실패는 privileged 입력을 독립 authoring 단계에서 반드시 거절한다고
가정한 TEST와 구형 인수 기대였다. 기존 namespace ABI의 host-network 거절 사례 및 새 호출 인수로
TEST를 보정했으며 생산 privilege/admission 조건은 낮추지 않았다. 이 후보·수정 전2·이전230은 최종245에
더하지 않는다. 새 `/tmp` PostgreSQL만 사용했고 종료 뒤 pidfile0이다. 전체 프로젝트 수집/실행은0이다.

## 실제 환경 대조 — 혼합 component이며 actual source 수용이 아님

같은 승인 Spark/helper의 현재 UID/boot/subject/exec 권한·R580.178.04와 기존 host manifest23·제품
Ready4/원래 Deployment UID·Secret 전체/비-release 해시를 먼저 확인했다. 새 권한·설치·GPU/ALL
재시험은 하지 않았다. 별도 읽기 전용 component에서는 현재478 Python 모듈을 메모리에서만 사용했다.
**독립 정책 입력은 LOCAL TEST**이며 실제 workload/참여자/source/pin의 인증 자료가 아니다.

첫 시도는 private 메모리 loader의 resource reader 누락으로 metadata 전 실패했다. 원래 CRI descriptor
bytes를 이용한 로컬 재현으로 loader만 보정했다. 두 번째는 개발 host UID1000의 TEST pin을 실제 root
입력 검사가 정확히 거절했다. 세 번째는 TEST pin13개의 owner label만 root용으로 명시 작성했다.
실제 filesystem pin이나 source를 채택했다는 뜻이 아니며 생산 검사는 그대로다.

그 결과 실제 GSP enter/return→V6 enter/return과 current27회를 확인했다. ALL/actor/hook/Begin 호출을
금지한 guard의 위반0·원래 FD 집합/profile 복원, host23/제품4/UID/Secret 전후 동일이다. 두 실패의
controller1과 성공 controller0를 구분한다. remote0는 JSON 전달 성공일 뿐 거절을 수용으로 바꾸지 않는다.
새 source·S1·archive·예약·Create/Start·GPU·DB35·Unknown/Credit/slot·host/제품 쓰기0이다.

이 대조는 **TEST 정책 + 실제 ARM readonly metadata**의 혼합 범위다. 실제 operator template·
Begin/Ready·사용자 LWS·독립 fence/physical 또는 비영 정산 수용은 아니다. 설치 prefix/image829를
새 source 전체 배포물로 부르지 않으며 원래 Gap을 새 v2 관측으로 소급 채우지 않는다.

## 감사와 다음 필수 작업

생산2/기존TEST1/신규TEST1 외 기존2099 source·SQL001..062/uv.lock/원본11/동결45·옛34자료 봉인을
보존했다. manifest SHA는 `e1edc56e3c2d2eddf595fa84628823da38ea238f031813dd150f96a1eaa8cac3`,
감사80+44+44+43자료의 SHA는 `25b0f98f4a9b9e7f4551239b3d6d950d402b2b0a9e81f8399c3de54beed9c52e`다.

다음은 **실제 독립 operator 입력과 현재 권한으로** 기존 v2 original startup→원래 signed Begin/Ready→
Create user cut/Start holder-current→동일 recorder의 Raw/archive/headACK·유실/재전송/재시작을 수용한다.
이어서 같은 실행의 적격 독립 driver/end/fence/전체 FD-VMA·현재 중앙 심사·같은 사용자 GPU/LWS 비영
정산 및 지원 실제 다중노드/진척·ETA/중지/drain→동일 설치 P2 사용자/복구→고정 P3/RC·RPO/RTO·
최종 안정 source 전수다. **v2 관측 준비를 반환용 v3 수용의 대체물로 삼지 않는다.**
완료 kernel/OS/ALL/metadata/공급 반복·동일 승인 재요청·새 source/project/tenant/SQL/timeout의
Unknown 우회0이며 **첫 배포판 미완료**다.
