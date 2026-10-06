# v0.381 — 실제 current provider 경계와 고정 전체 회귀

기준 `5b57976`, 제품 소스 v0.379·DB schema062 유지. 실제 pilot image350/
node payload9b8e9c8/native pair365는 개발 소스·로컬 시험과 구분한다.
검증 기록은 [원문 참조](../evidence/runtime-current-provider-full-regression-v0381-2026-10-06.json)에 둔다.
첫 팀 사용 배포판은 아직 미완료다.

## 실제 환경과 원래 Unknown

2026-10-06 14:06:33 UTC, 같은 subject/cluster/namespace/node UID·boot/API350를
전후 확인했다. node2·namespace Ready Pod6·API TLS live/ready200이며 노드 꺼짐을
원인으로 보고하지 않는다. gp_api password/TLS verify-full의 REPEATABLE READ/READ ONLY
거래에서만 조회했다. 기존 user-LWS는 Cancel/gen2/Stopping/ReleaseUnknown/ApiAbsent,
기한 경과 상태다. 예약·Credit Unknown1씩, 적격0, usage/ledger0, schema62다.

같은 원래 attempt의 allocation snapshot/release fact/observation link0이고,
중앙 독립 allocation/release source·registration·session·snapshot/fact·candidate provenance0다.
일반 batch 복구 issuer/challenge/evidence/decision도0이지만 그것을 LWS 반환 경로로 사용하지 않는다.
Credit enabled/uncertain/enforced가 모두 true인 경우에만 READ ONLY 거래 안에서 기존 prepare의
가격 pin/DML 전 `CreditExposureUncertain(409)`을 확인했다. 진단 Actor는 실제 사용자 인증이 아니다.

14:06:40 UTC 두 기존 RO helper의 신원·host-root RO mount를 전후 확인하고 지정
`/var/lib/gpu-platform/runtime-custody`와 parent 메타데이터만 stat했다. workstation1은
parent 존재/지정 경로 부재, spark는 parent/지정 경로 부재다. 다른 경로나 프로세스의 부재,
물리 반환 또는 future launch fence를 증명하지 않는다. key/journal/raw 내용은 읽지 않았다.
실제 host/network/RBAC/자격/DB DML·Unknown·Credit·slot 변경0, 보존35DB 접촉0이다.

## 빠진 기능을 권한 문제와 구분

GPU node의 `restore`와 최초 provisioning은 배포자가 공급하는 cooperating current reader를
요구한다. `CurrentRuntime`은 trusted provider의 결과 타입이지 물리 할당을 발급하는 구현이 아니다.
제품·scripts Python635파일의 직접 constructor call-site 조회0과 일곱 계약의 코드 검토를 보존한다.
AST 조회만으로 외부 provider의 존재를 부정하지 않는다. 실제 중앙 source0는 별도 실측이다.

CPU의 `InstalledSandboxCurrent`는 구체 구현이 있지만 GPU 할당 권위로 사용할 수 없다.
allocation publisher는 **공급된 원래 snapshot**을 기존 signed journal/outbox/head/ACK에 잇는다.
allocation head reader는 source 현재성을 확인하며 allocator가 아니다. device installer의 BPF
open/mknod 제한은 GPU context 회수·독립 물리 반환 증거가 아니다. OS deadline readback도
독립 GPU deadline issuer를 대신하지 않는다. 이 부품들의 합성 통과를 actual positive 실행으로
올리지 않는다.

따라서 다음 구현은 더 많은 default-positive callback이나 source 이름 생성이 아니라,
실제 할당 effect/result를 발급하는 cooperating allocator/current provider와 독립 집행을
같은 원래 creation lease·kernel custody·signed journal에 연결하는 것이다. 새 회계기나 권위
상태를 중복 생성하지 않는다. provider의 실제 effect 이전 Open을 만들거나 과거 원문을 소급
발급하지 않는다. source 신원·ACK·현재 중앙 permission은 각각의 조건으로 유지한다.

## 전체 회귀

원래 source1,213을 고정하고 전체400파일9,854개를 비중복 네 묶음으로 실행한다.
각 묶음은 자체 새 `/tmp` PostgreSQL만 사용하고 실제 클러스터·보존35DB에 쓰지 않는다.
기존 supervisor/Popen handle·PID/start ticks·log/XML/terminal을 보존한다. 관측 timeout을
종료나 재실행 허가로 해석하지 않는다. 진행 log 수는 최종 실행/통과 수가 아니다.

최종 terminal 뒤 실행·통과·실패·오류·skip와 원래 source 불변성을 검증 기록에 확정한다.
이 전수는 로컬 개발 회귀이며, actual P1/P2/P3 수용 이후 고정하는 최종 release candidate와
구분한다. v380 관련575 통과와 이전 offline/설치물 시험을 이번 전체 결과에 합산하지 않는다.

## 다음 필수 구현·시험

1. P1-O3: 실제 cooperating allocation issuer/current provider의 원래 effect/result·Open과
   source/Owned/중앙 권한을 연결한다. 신규 시작과 원래 Unknown의 복구는 별도다.
2. 기존 승인과 영향이 일치하는 실제 CNI/native 연결, same 실행의 CPU/GPU·독립 deadline/
   launch fence/physical release·비영 중앙 usage/release/원장/Credit·멀티노드 수용을 진행한다.
3. 같은 설치의 offline P2 공식 API/CLI/worker 여정과 실제 P3 복구/RPO/RTO·고정 RC를 수용한다.

이미 승인한 host 조합을 반복 질문하지 않는다. 자동 검토에서 실행 전 거절된 추가 NET 변경을
기존 privileged helper로 우회하지 않는다. 원래 Unknown은 적격 원문과 기존 중앙 심사 없이는
해제하지 않는다. 새 namespace/DB/tenant는 격리 근거가 아니며 기존 위험의 우회가 아니다.
다른 실제 설치를 선택하려면 원래 미확정 실행과 겹치지 않는 물리 자원·상위 예산 경계 및
대상 신원을 먼저 입증한다. 모든 과거 Unknown 해제를 배포 완료 조건으로 추가하지 않는다.
