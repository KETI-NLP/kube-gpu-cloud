# 원래 mmap 문맥·자식 VMA와 사용자 resource 계보 연결 — 로컬

2026-10-24 · 개발v0.829/schema064 · 기준 `83cab2e17dafa0f6860160943c3ef58aec9b533f`.
[검증](../evidence/mapping-context-user-ancestry-2026-10-24.json) · [현재 상태](status.md).

후속 [같은 S1 자식 Raw·사용자·중앙 전달 회귀](mapping-context-child-s1-delivery.md)가
아래 빈 joint S1 fixture의 로컬 검증 공백을 보완했다. 실제 자식 kernel/source 수용은 아니다.

## 필요한 연결과 구현

기존39 형식은 직접 mmap→원래 setter 문맥/typed resource와 joint VMA의 복제·open·
close·공개 객체 free를 따로 보존했다. 사용자 view는 VMA의 NVFP/file과 Root 관계를
보여 주지만 자식의 원래 mmap/resource 연결을 조립하지 않았다. P1-O3/R2의 같은
실행·할당 출처를 검토하려면 파일 라벨에서 backing을 추정하지 않는 연결이 필요하다.

기존 `runtime_rm_user_vmas` 모듈에 `mapping_ancestry`와 `MappingAncestry`,
`MappingContextUserView.mapping_ancestry`를 구현했다. 새 capture나 별도 source,
저장소·queue·회계기를 만들지 않고 기존 Raw COMMIT 뒤 사용자 선택 경로에서만 조립한다.
계보 한 행은 원래 Observation, 원래 MappingLink, 같은 select 호출에서 만든 원래
ResourceLink 객체를 참조한다. ResourceLink의 기존 native 원점/사용자 cut 선택 상태와
불확실성을 그대로 사용하며 별도 가격·usage/release·Credit 계산은 없다.

joint 객체의 직접 부모를 identity로 따라 원래 mmap에 도달한다. 부모의 원래
namespace/ordinal과 secondary open/close 객체도 같은 원래 부모를 가리켜야 한다.
같은 파일/Root·동등한 객체·일치하는 generation 라벨만으로 다른 decode의 객체를
채택하거나 부모를 다시 연결할 수 없다. mmap/context/joint의 독립 clock을 숫자로
비교하지 않는다. 한 호출에만 존재하는 bounded dictionary는 최대256개 관측 행의
조상 탐색을 공유하며 source 현재성 cache나 복구 후 권위가 아니다.

## 유지하는 미확인 상태

독립 open/미확인 close에 원래 mmap 부모가 없으면 계보와 resource는 None이다.
같은 파일과 Root가 보이더라도 부모를 추정하지 않는다. 직접 mmap은 있지만 문맥이
누락된 경우도 typed resource에 임의로 연결하지 않는다. pending/실패 mmap은 원래
문맥 요청을 보존하되 성공 설치로 해석하지 않는다.

NULL/미완료 복제, provisional 자식, close/free는 원래 부모 계보를 보존할 수 있지만
실제 자식의 생성·설치·현재 생존이나 전체 backing 종료는 별도 사실이다. 특히 공개
VMA free는 GSP 지연 완료·외부 위임 종료·GPU 물리 반환·future-launch fence가 아니다.
모든 mapping_backing_identity_verified/complete_FD_VMA_history/physical_authority/
accounting_eligible flag는 init=False/False다. 기존 mmap/joint/context unresolved
tuple과 cut 밖의 alias/resource를 버리지 않고 원래 객체 참조로 유지한다.

## 로컬 검증 범위

신규38사례는 합성 native39의 직접/자식/손자·NULL/미완료/종료·주소 재사용·빈 user cut,
부모 미확인·동등한 외부 객체·cycle·resource coverage·동일 inventory 내부 부모 재연결,
문맥 누락/pending·독립 clock·동시2독자·새 Python 프로세스2개의 재해석을 검증한다.
cold 순수 해석은 새 객체들 내부의 원래 연결을 확인할 뿐 실제 source 재시작·권한
회복·물리 lifetime의 증거가 아니다.

기존 로컬 S1/COMMIT·held-user 시험은 직접/설치 actor의 같은 기존 경로를 사용한다.
context fixture의 joint 표는 비어 있고 직접 mmap 문맥은 존재한다. 새 계보 필드가
COMMIT 뒤 발행되고 holder 상실 후 view는 거절되며 Raw/Gap은 보존됨을 검증한다.
자식 계보의 별도 합성 full39 시험과 이 S1 직접 mmap 시험을 실제 자식 kernel capture
또는 실제 사용자 LWS/GPU 수용으로 합치지 않는다. 기존 joint/35형식도 회귀한다.

## 실패 이력과 실제 결과

초기 TEST의 Scope 비교/잘못된 decode Scope2실패를 그대로 보존했다. 합성 joint VM의
cgroup 설정을 실제 capture 신원으로 취급하지 않고, 원래 context Root scope로
재해석하도록 시험 구성을 바로잡았다. 제품 Scope/권한 guard를 완화하지 않았다.
원래 missing mapping_ancestry AttributeError red1을 재현했다. 후보33통과 후 누락/clock/
cold/원래 부모 재연결 사례를 추가했고, 다른 missing edge가 먼저 거절한 예비1통과는
정확한 재연결 검증으로 부르지 않는다. 나머지 원래 참조를 보존한 red1에서 DID NOT
RAISE를 재현한 뒤 원래 origin/secondary-target 검사를 보강했다. 최종 수에는 예비33/
단일red/이전62·260을 합산하지 않는다.

같은4190파일 SHA의 겹치지 않는 두 원래 실행을 수용했다.

- final-pure:9전체파일193수집/193실행/193통과·579phase·원래 session82892/
  sandbox PID7/birth921618149·pytest/driver exit0·JUnit586.788초.
- final-held:3전체파일16수집/16실행/16통과·48phase·원래 session8823/
  host PID4137007/birth921618480·pytest/driver exit0·JUnit3548.236초.
- 합계12전체파일209수집/209실행/209통과(신규38)·627phase다. 각 실행 전후와
  두 실행 사이 전체 SHA가 같고 nodeid 중복0이다. 단일 명령209 또는 전체 프로젝트
  회귀로 표시하지 않는다. 원래 느린16을 재시작하거나 우선순위를 바꾸지 않았다.
- Ruff/format4파일·mypy `--follow-imports=silent` 제품2모듈·diff가 통과했다.
  SQLite/합성 actor fixture를 사용했고 PostgreSQL fixture/실제 cluster/BPF/GPU/
  source365/보존35DB 접근은0이다. 이전 실제 DB149 fingerprint를 새 검증으로 재사용하지 않는다.

문서 변경 전 감사 `/tmp/gp-mapping-ancestry.4HoH1CFY/audit-result.json` SHA
`ab28e9fb37dfdce3f969ccb693825f28b4b4815176d12a899dbc3a7c6f53e4ef`/89참조가 원래 collection/phase/
JUnit/terminal/source·초기 실패와 정적 결과·897payload 차이를 결속한다.
최신 공개 증거와 상태/인계 문서를 갱신한 뒤 원래 시험 비문서 SHA·SQL64/lock/
원본11·동결/역사 자료 보존을 검토했다. 15개 변경 파일·감사89참조·상대 링크9539개와
문서 계약268항목/원본hash11·fence 균형 검사를 통과했다. 실제 cluster 변경/전체 회귀는0이다.

## 공급·실제 수용 경계와 다음 필수 작업

현재 payload897개 중 runtime_rm_user_tasks/vmas 두 파일만 기존 설치물과 다르다.
개발 payload canonical SHA는0fabe6c62c719aeba1e3a5a79f38f6e110455cb9d8bfc7f8c2d0c423d7c20a7e다.
이번 새 build/중앙 image/ARM 설치/롤아웃은 하지 않았다. 설치된37a3a524 prefix와
현재 개발 소스의 사용자 계보 기능을 동일하다고 주장하지 않는다. wire39·기존35/37·
native/bytecode/공식 verifier packet·SQL64/uv.lock은 바뀌지 않았다.

P1-O3/R2의 적격 독립 allocation/backing/공유·위임/deferred/GSP/end/fence 생산자와
실제 원래 실행창/current, 같은 사용자/source/S1/Raw/archive/headACK·유실/재송/재시작,
비영GPU 중앙 정산·다중노드는 계속 필수다. 별도 context 비장착 BPF scope는 승인
미수신이며 우회하지 않는다. 승인 후에도 새 HEAD/current·동일 packet을 확인해야 한다.
이번 계보 연결이나 비장착 verifier 성공을 물리 권위로 승격하지 않는다.

이후 같은 설치의 P2 공식 offline/TLS/분리 역할/API·CLI·worker 여정과 P3 공동복구/
무결성/RPO-RTO/동시·in-flight/최종 전체 회귀/RC를 완료해야 한다. 완료한 uncordon/RW3,
단독 설치·공급·중앙 전환·Raw 유실 행렬을 다음 작업으로 반복하지 않는다.
source365 key/raw, 보존35DB, 실제 Unknown/Credit/slot 변경0·첫 배포판 미완료다.
