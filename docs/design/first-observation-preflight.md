# P1-O3/R2-A — 공식 관측 준비 v2와 반환 준비 v3의 선행조건 분리

현재 후속: [공식 VMA 진입 보정](first-vma-observation-preflight.md)에서 v2의 기존 VMA 선택과 예약 전 공개 ABI/current를 연결했다. 관련13전체파일303통과·새 코드 미설치·실제 source/GPU 수용0이다. 아래 Root-Free 단독 허용 설명은 당시 이력이며, 반환용 v3의 필수 ALL/비전환 경계는 유지한다.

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

## 공식 source 조립과 실제 FIRST 준비 후속

2026-10-22 / 기준 `eda295c` / [후속 검증](../evidence/original-observation-source-binding-2026-10-22.json).

preflight 앞의 공식 조립에도 별도의 무조건 v3 의존이 남아 있었다. `_main`은 정상 v2에서도
independent_deadline/launch_fence/physical_release 입력을 읽고 release_sources에 넣었다.
원래 loop 자체를 실행해 allocation-only v2의 KeyError를 재현했다. 이는 중앙 Unknown 차단이나
새 Kubernetes 승인이 필요한 문제가 아니라 공식 실행 연결 결함이다.

생산 script1의 `bind_original_release_sources()`로 이 loop만 대체한다. 입력을 canonical JSON으로
분리하고 명시 v2는 driver/release_sources 혼합을 거절한 뒤 반환용 입력을 읽지 않는다. 명시 v3는
원래 driver·원래 release 선언·새 독립 source3개의 기존 strict decoder를 모두 통과해야 하며 고유
session을 부여한다. 누락·중복·오염·미지원 mode를 관측으로 바꾸지 않는다. source 발급/파일 IO/
권한 부여가 아니고, 후속 전체 template/current/권한/native/ALL·기존 중앙 회계는 유지한다.
AST 대조에서 `_main`은 loop→함수 호출/결과 연결 두 문장 외 동일하고 기존 다른 함수도 동일하다.

관련 **8파일264 수집·실행·통과(신규19/기존245),792 phase·실패/오류/skip0·경고2·원래 pytest와
driver exit0·33.90초**다. v2 전체 compiler→관측 preflight·불필요 source 미접근·혼합 거절, v3 전체
compiler·driver/source3개 보존·부분/중복/오염 거절·16동시와 반복 후 입력 유실 거절을 확인했다.
기존 startup의 실패/응답 유실/재시작 경계도 같은 관련 묶음으로 재검사했다. baseline2실패와 후보
263통과/1실패는 별도 보존한다. 후보는 detached JSON의 tuple/list를 직접 비교한 TEST 오류였고,
canonical 비교로만 보정했다. 실행 로직은 후보 뒤 변경하지 않았다. 별도 기존 FIRST root20건/60 phase와
layout30건/90 phase도 각 수집·실행·통과/exit0다. 전체 프로젝트 회귀는 실행하지 않았다.

### 실제 준비와 차단 종류의 구분

동일 pilot의 GET7로 Unknown revision6/held180µC·charged0/exposure 차단·quota6범위2/2를 확인했다.
같은 발급자/원래 사용자 token만 메모리에서 단기 갱신했고 issuer/자격 변경이나 비밀 저장0이다.
원래 임시 TLS tunnel도 종료했다. 이는 현재 상태 확인이지 예약·반환 권한이 아니다.

TEST 정책 없이 실제 승인 Spark의 설치770개 payload/manifest·실행 파일·kubelet·PID1·socket을
읽었다. original lifetime FD는 보유하지 않는 pre-reserve metadata다. 이 비활성 prefix에는 state 부모도
없었고 첫 부모 읽기는 생성 전 실패했다. 기존 GPU toolkit helper의 host root는 read-only였다.
공식 layout이 거절된 뒤, 모든 mkdir를 syscall 전에 차단한 readonly 진단으로 입력 검증은 첫 mkdir까지
도달하고 state/root/native/cni 네 경로가 여전히 부재임을 확인했다. 자동 재시도/부분 경로 채택은 없다.

이미 승인된 hostPID/AppArmor/read-only host root/RW platform-parent 범위보다 좁게 임시 Pod1과
ingress/egress 차단 NetworkPolicy1을 만들었다. **정확한 비활성 설치 prefix만 RW**이며 capability는
SYS_CHROOT1뿐이다(SYS_PTRACE/SYS_ADMIN0, privileged0, SA token mount0, GPU 요청0).
원래 prefix/manifest·미생성 경로를 재검사한 공식 `prepare_layout()`가29개, 기존
`prepare_runtime_native_root.prepare()`가1개를 root0700으로 만들고 fsync했다. 키/source/CNI 설정/
서비스·daemon·GPU·DB/회계는 시작하지 않았다. 기존 설치23개/제품 배포물도 바꾸지 않았다.

원래 UID 조건부 삭제로 임시 Pod/Policy를 정리하고 부재를 확인했다. 이후 private wrapper가 OIDC까지
포함한 deployment5개를4개로 잘못 세어 controller exit1이었다. 생성·정리를 반복하거나 controller를
성공으로 덮지 않았다. 별도 readonly 최종 검증은 원래30 directory pin·새 파일0/native-root empty·
host23·제품4+OIDC1/UID/spec/Ready5·임시 UID2개 부재를 확인하고 exit0으로 종료했다. 새30경로는 보존한다.

고정 source2104 중 다른 기존2102·SQL001..062/uv.lock/원본11/동결45·옛 봉인과 새 /tmp PG 정리를
대조했다. manifest SHA는 `48cb21e6bf2d6fc04eabdc0c88aafb858a0c3638591db955fdfa26ffc353a08a`,
감사 SHA는 `8a640cfb41b9eb45ad55840bfb5240ffce886691d7fabe47417560208ac974af`다.

### 다음 개발과 시험

이번 실제 FIRST 경로/입력에 관측용 source 설정과 원래 startup/Begin/Ready를 결속하고, 실제 member의
Create user cut/Start current부터 같은 recorder의 Raw/archive/headACK·유실/재전송/재시작을 수용한다.
기존 Unknown의 적격 원래 복구 또는 구체적 위험 분리는 별도 필요하다. 새 경로/source/project/tenant로
같은 예약을 우회하지 않는다. 적격 독립 driver/end/fence/전체 FD-VMA·같은 사용자 GPU/LWS 비영 중앙
정산/지원 다중노드→동일P2→고정P3/RC·최종 안정 source 전수는 남는다. v2 관측/빈 경로/새 metadata를
source 인증·물리 반환·fence·정산 수용으로 쓰지 않는다. **첫 배포판 미완료**다.
