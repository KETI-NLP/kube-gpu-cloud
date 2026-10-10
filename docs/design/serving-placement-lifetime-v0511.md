# v0.511 — 배치 승인과 실제 실행 신원·수명 분리

기준 `238985e` / v0.510 / schema062다. [검증](../evidence/serving-placement-lifetime-v0511-2026-10-11.json)을 따른다.
같은 Draft/정책/Ready scope/원래 RuntimeClass와 P1→P2→P3 첫 팀 사용 배포판 목표를 유지한다.
이번은 기존 정상 placement/prepare/원자 admission의 제품 코드 보정이다. 새 상태 권위·native profile·source·회계·SQL은 없다.

## 확인한 의존성과 수정

배치 승인은 아직 생성되지 않은 실행 attempt/deadline을 요구했지만, 기존 `ServingGroups.create`는 이를
원자 admission에서 얻은 진짜 workload attempt와 grant deadline으로 덮어썼다.
반면 승인 만료는 그대로 넘겨, 긴 운영 승인(예:23시간)을 짧은 사용자 실행에 결속하면
`WorkloadBinding`의 `expires_at <= deadline` 검사를 만족하지 못했다.
approval 수명과 사용자 프로그램 시간을 구분한 v509 실제 scope의 다음 정상 prepare에 영향을 주는 결함이다.
없는 future execution 값을 작성하게 하거나, 운영 scope/승인을 짧게 반복 생성하는 것으로 우회하지 않는다.

`WorkloadReferences`는 현재 위치·정책·자원·UID·보안 참조의 공통 구조다.
별도의 `PlacementBinding`은 같은 구조와 **승인 issued_at/expires_at**만 필수로 요구한다.
legacy attempt/deadline은 과거 승인·파일의 호환과 불변 이력을 위해 선택적으로 읽지만 실행 권위가 아니다.
unknown 필드·UID/노드/보안·GPU pairing·네트워크/저장소·승인 수명 검사는 유지한다.
기존 `user-serving-placement-v1` JSON/API/CLI 경로를 재사용한다. 사용자 credential/API origin 선택이나 새 발급 경로가 아니다.

실제 `WorkloadBinding`은 별도 타입으로 **attempt/deadline이 계속 필수**다.
`PlacementBinding`은 이를 상속하지 않으며 legacy 필드를 채워도 model 인스턴스를 native/compiler 실행 입력으로 쓰지 못한다.
순수 GET 의존성 검사만 정확한 approval 타입을 허용한다. raw 실행 dict는 여전히 엄격한 `WorkloadBinding` 검사를 통과해야 한다.
기존 compile/native/permission/source/current·Owned·allocation/fence 검사를 약화하지 않는다.

정상 PostgreSQL `ServingGroups.create`는 같은 기존 admission transaction 안에서 다음을 수행한다.

1. 현재 DB clock으로 원래 승인 수명을 다시 검사한다.
2. 기존 원자 자원/Credit admission이 만든 진짜 workload attempt와 grant deadline을 사용한다.
3. 실행 만료를 `min(원래 승인 만료, 실제 실행 deadline)`으로 제한한다.
4. 엄격한 실행 `WorkloadBinding`을 검증하고 기존 compiler로 실제 group/manifest를 저장한다.

승인·policy·scope 자체를 연장하거나 사용자60초 한도/tenant 보호를 바꾸지 않는다.
current 권한/CAS/승인 generation/불변 이력/멱등성/원자 원장·감사는 기존 경로 그대로다.
실패는 transaction rollback이며 Unknown 예약/Credit/slot의 timeout/SQL 해제가 아니다.
더 짧은 승인 만료는 그대로 유지한다. 과거 profile JSON과 기존 실제 group은 소급 재작성하지 않는다.

## 공식 사용 경로와 설치 차이

업데이트된 제품에서 placement publication의 `profile.runtime`에는 현재 참조와 승인 issued_at/expires_at을 넣는다.
아직 없는 attempt/deadline을 입력하지 않아도 된다. 다음 명령은 기존 운영자 API/CLI 경로이며 실제 실행을 허가하지 않는다.

```sh
gpuctl serving placement-publish DEPLOYMENT PROFILE /tmp/PRIVATE-APPROVAL.json \
  --revision 0 --key ORIGINAL-IDEMPOTENCY-KEY
```

reserve/prepare/worker/native는 각각 현재 권한을 다시 검사한다. publication/placement-check는 실행·물리 반환 receipt가 아니다.
이번 실제 pilot에는 **새 계약을 아직 공급하지 않았다**. 기존 image455/API Pod에서 schema를 직접 읽었고
placement runtime에 attempt/deadline을 여전히 요구함을 확인했다. 개발 소스의 통과를 설치 제품의 수용으로 표시하지 않는다.
지원하지 않는 설치 API에 없는 실제 execution 값을 채워 publication/reserve/start를 시도하지 않았다.

기존 승인 범위에서 원래 API Pod의 installed gpuctl/pinned TLS로 user/operator whoami·Draft1·정책2·placement0,
scope `1827ef49-bbf0-4665-8826-0bd7a05005b4` Ready5/고정 만료2026-10-11T15:08:20.940314Z·Credit balance를 읽었다.
private stdin/devshm 임시 자격은 원래 process 정상 종료 때 제거했다. issuer/key/source/Secret 변경은 없다.
owner GET-only는 제품4 UID/full spec/Ready1·두 node UID/boot/helper/원래 endpoint,
RuntimeClass 원래 UID `9aba8580-3e6b-4b5c-aa3f-4c5c77996a4f`가 직전 실제 증거와 같음을 확인했다.
직접 DB 접속/old pilot DB/보존35DB 접속·실제 resource/RBAC/host/kubelet/GPU mutation은0이다.
정상 API 내부 DB 조회와 직접 DB 접속0을 구분한다.

## 시험·보존

신규9개는 새 `/tmp` PostgreSQL과 TEST cluster에서 긴/짧은 승인·진짜 attempt/deadline·60초 실행 cap,
과거 필드의 비권위/불변 이력·catalog 재시작/replay·16경쟁 단일 group/admission·native 타입 거절·닫힌 구조를 검증한다.
기존 관련 placement/current 변화·CAS·철회·prepare·runtime-class·compiler·native request 회귀를 함께 실행한다.
최종 관련8파일 **299 수집/실행/통과**·신규9·314.91초/JUnit314.791초·fail/error/skip0·경고2다.
전체533파일 **14,588 수집만/전체 실행0**·수집4.24초다. 합성 cluster는 실제 allocation/fence 증거가 아니다.
첫 집중 시험의 schema 조회 오류2/통과7은 원문으로 보존했고, 실제 attempts/ledger와 JSON 정규화 단언만 교정했다.
집중 재검사9 통과도 최종 관련 통과 수에 더하지 않는다. 제품 guard·회계·quota 완화는 없다.
native70·SQL001..062/uv.lock63·원본11·동결45·서명 이력·직전 private78 SHA를 보존한다.
source1451 중 변경4/신규 test1 외 기존1446 불변이다. OpenAPI 배치 입력은 approval schema를 사용한다.
실제 실행 계약의 Python 필수 필드는 직전 WorkloadBinding schema와 별도로 대조하며 attempt/deadline을 유지한다.

## 다음 P1-O3 — 공급과 최초 native 기동

새 승인 계약/기존 checked startup을 coherent offline 제품/whole 조합으로 공급하고 같은 실제 Draft/scope의
current placement·engine·실제 group/attempt/Pod UID를 정상 경로에서 연결한다.
운영자 수작업의 가상 execution 값을 줄였지만 **whole의 full Run/Create 원문 선요구는 아직 해결하지 않았다**.
`OriginalSandboxRPC.run`은 Run 전에 미래 Create template까지 현재 Pod/중앙 프로그램과 대조한다.
원래 authenticated kubelet 요청의 이미지·명령·환경·마운트/opaque 필드 승인과 실제 native 효과의 순서를
분리해 연결해야 하며, 단순 optional/검사 제거·미래 wire fixture·미완전 입력 node signal은 없다.

완전한 원래 source/native/permission/driver 입력→공식 whole/current 결속→승인 workstation1 한 node
checked 전환/first whole/비소유 packet/조건부 원복이다. 전체 RKE2/containerd·다른 node 변경은 아니다.
양 arch CNI/실제 NP·지원 GPU·독립 raw/archive/headACK/재전송/current/철회/물리 반환과 same-user 기존 비영 정산/멀티노드,
같은 P2 offline/API/CLI/worker 사용자·장애·복구→P3 운영/RC/최종 전체 회귀를 유지한다.
동일 승인 반복/선택 UI·기능/목표 축소/Unknown 강제 해제0·첫 배포판은 미완료다.
