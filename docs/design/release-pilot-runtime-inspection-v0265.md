# pilot runtime 설정의 제한된 로컬 검사

2026-10-04 추가: [v0.276 사용자와 runtime 범위](release-pilot-user-runtime-scope-v0276.md)는 기존 검사기에
고정 imports 패턴/occurrence index와 unknown 개수만 추가했다. 정규화·glob·추가 읽기/승인·active config/authority는
계속 false다. 실제 두 root의 같은 SHA와 config-v3.toml.d/*.toml 패턴을 확인했고 관련165/165·전체6,202 수집만이다.
추가 디렉터리 읽기 범위는 별도 응답 대기이며 아래 개수만 보고하던 출력 계약/승인 대기는 v0.265 당시 이력이다.

2026-10-02 KST, 기준 `9fa5267`, 개발 증분 v0.265다. 제품 package 소스는 v0.263, 실제 image는
v0.259/schema062를 유지한다. [증거](../evidence/release-pilot-runtime-inspection-v0265-2026-10-02.json),
[현재 상태](status.md), [남은 티켓](../handoff/sol-development/04-remaining-work.md)를 함께 본다.

P1-O3의 실제 runtime 조사에 필요한 private config 검사기를 저장소에 구현했다. 이전
[metadata inventory](release-pilot-authority-inventory-v0264.md)는 host 설정을 읽지 않았다. 이번 도구도 원격
수집기·집행기·authority가 아니다. 승인된 입력을 검토할 때 임시 정규식으로 config/registry 비밀을 출력하거나
생략된 값을 활성 설정으로 오인하지 않도록 bounded TOML projection과 실패/경쟁/재시작 시험을 제공한다.

## 입력과 출력 계약

`scripts.inspect_release_pilot_runtime`의 `--config-file`은 absolute owner-private regular/single-link 파일,
`--expected-sha256`은 검토한64자리 소문자 SHA-256이다. 기존 `_private_regular`의 no-follow/nonblocking FD 검사를
재사용하고1MiB 상한·실제 길이·읽기 전후 inode/device/size/mode/owner/link/mtime/ctime를 비교한다. atime은 일반 읽기로
바뀔 수 있어 비교하지 않는다. SHA를 확인한 뒤 UTF-8/TOML을 파싱한다. empty·FIFO·symlink·hardlink·public mode·
크기 초과·입력 경쟁·잘못된 SHA/선택 field shape는 실패한다. TOML parser 상세 오류나 입력 경로/원문을 stderr에
내보내지 않는다. CLI는 exit1과 allowlist의 입력/SHA/TOML/경쟁/private 파일 오류 코드를 반환하고, 알 수 없는
예외만 고정 `RuntimeProfileInspectionFailed`로 숨긴다. 실패 원인을 모두 같은 코드로 합치지 않는다.

현재 지원 형식은 명시적 `version=3`이다. v2나 생략 version을 v3로 자동 변환하지 않는다. 일반 containerd의 모든
설정을 검증하는 도구도 아니다. imports는 개수만 보고하며 파일·glob·URL을 열지 않는다. 빈 imports라도 활성 config나
생략된 native defaults를 증명하지 않으며 `imports_resolved`와 `runtime_binary_or_active_config_verified`는 false다.

| 설정 | 제한된 보고 | 수용하지 않는 의미 |
| --- | --- | --- |
| NRI disable/disable_connections | 명시 bool 또는 생략 null | subsystem 실제 활성·plugin 등록 |
| socket/plugin/config path | 고정 allowlist 값 또는 declared/null | socket 접속·임의 경로 읽기 |
| default validator | table/enable, required 항목 수, tolerance key 존재 | launch-fence·독립 deadline·우회 불가능 |
| runtime handlers | 알려진7개 이름·type/path/BinaryName·SystemdCgroup, 다른 handler 수 | 실행 binary/RuntimeClass 적용·물리 반환 |

root `required_plugins`와 NRI default-validator의 required 항목은 별도 개수다. 후자는 외부 plugin만의 목록이나
독립성 증명이 아니므로 출력명도 `required_nri_plugin_count`다. root disabled 목록의 exact NRI ID
포함 여부도 단순 선언 비교다. 알 수 없는 handler/type/path·required 이름·annotation 값은 원문이나 개별 hash로
출력하지 않는다. 선택 field 안에 임의 비밀을 넣어도 알려진 고정 값 외 문자열은 출력에서 빠진다. registry의
username/password/identitytoken, env·임의 table·imports 목적지도 보고하지 않는다. 전체 입력 hash/길이는 대조용이며
이 hash가 node/boot·외부 신원·독립 집행을 인증하는 것은 아니다.

필드명은 기존 v0.47 연구에 보존된
[K3s NRI config](https://raw.githubusercontent.com/k3s-io/containerd/v2.2.3-k3s1/internal/nri/config.go),
[NRI0.11 validator](https://raw.githubusercontent.com/containerd/nri/v0.11.0/plugins/default-validator/default-validator.go)의
pinned 원문/hash를 재대조했다. runtime type/options는
[K3s CRI config](https://raw.githubusercontent.com/k3s-io/containerd/v2.2.3-k3s1/internal/cri/config/config.go)를 참조한다.
이번 web 조회에서 NRI 일부 경로는404/cache miss였으므로 새 다운로드 성공으로 세지 않는다. 고정 원문은 native
binary attestation이 아니다. upstream 원문을 제품 구현으로 복제하지 않았다.

## 로컬 실패와 경쟁 시험

신규1파일68건과 기존 target/private FD·node import·local image probe3파일의 최종 수집/실행/통과는125/125/125다.
4.45초·exit0·실패/오류/건너뜀0·경고2다. 전체5,860은1.42초 수집만이다. 선행67/124/125통과와 이전 소스 전체 수집은
최종 cohort와 중복이며 합산하지 않는다. 관련 실행의 최초 파일명 오기1회는 exit4·실행0으로 별도 보존했다.

시험은 fixture TOML·private 파일·native CLI3프로세스와32동시 reader를 사용한다. 같은 입력의 두 CLI 결과가 같고,
registry/선택 field 비밀·malformed TOML의 stderr가 안전하며 내용·mode·link·mtime 경쟁을 거절한다. imports를 읽거나
외부 process/network를 호출하지 않는 순수 검사와 실행/정산 권한false를 검증했다. CLI 성공은 실제 node profile,
allocation/fence·GPU 실행·사용자 LWS 정산 수용이 아니다. Ruff/format2파일·mypy1파일도 통과했다.

## 실제 영향과 다음 작업

이번 cluster 접촉·node exec·host config 수집·새 observer·권한·노드/Operator/runtime 변경·DB 연결은0이다.
OIDC/JWKS·Secret·Deployment/PVC·source/key/outbox·원문·usage/release·원장/Credit도 변경하지 않았다. 새 accounting이나
authority port를 만들지 않았고 Unknown을 보존한다. SQL/lock63·원본11·동결45와 제품 package 원문은 그대로다.
보존35DB·새 PostgreSQL/API/tunnel을 시작하지 않았다. 새 wheel/image·offline 재설치도 필요 없이 반복하지 않았다.

다음 P1-O2 actual 단계는 별도 승인된 현재 운영자 인증→공식 CLI raw16 intent/verify·source witness→같은 PVC/API
재시작이다. 공개 JWKS 회전의 승인 응답은 아직 대기이며 이 검사기로 인증을 우회하지 않는다.

O3 actual 조사 전에는 현재 helper Pod/controller UID·두 GPU node/boot·읽을 config/file/field·imports 조사 범위·민감
입력 목적지·비밀 제외·영향을 고정하고 기존 승인과 대조한다. `project(raw, reviewed_sha)`는 승인된 수집기의 메모리
입력을 재사용할 수 있지만 수집 동작을 이번에 구현/실행한 것은 아니다. 원문을 private 파일로 옮기는 승인도 이 문서로
만들지 않는다. unknown 값/생략/imports가 있으면 추가 조사 대상이며 실제 집행 profile과 우회·단절·기한·모든 generation
반환의 독립 증거 없이 source를 적격으로 승격하지 않는다. 전역 required plugin·CRI proxy·DRA advertiser 전환·GPU
reset은 자동 실행하지 않는다. 실제 source는 기존 중앙 심사와 비영 정산으로 잇고 이후 지원 GPU·같은 설치 P2/P3·
고정 RC 전수 회귀를 수용해야 첫 배포판이 완료된다.

## 다음 실제 실행의 범위 감사

2026-10-02 12:34:22~12:34:23 UTC [추가 증거](../evidence/release-pilot-next-scope-audit-2026-10-02.json)는
제품 소스를 바꾸지 않은 실제 metadata 점검이다. 기존 cluster/제품 namespace·subject·두 node UID/boot가 같고
Ready/uncordoned다. 기존 gpu-operator toolkit helper는 각각 Running/Ready·restartCount1이며 두 조회 사이
Pod/controller UID·container ID/image·count가 같다. 과거 재시작0을 요구한 임시 진단의 실패2회는 node 장애나
host profile 부적격을 뜻하지 않는다. 불필요한 조건을 제거한 최종 점검1회는 exit0이다.

읽기 대상은 workstation1의 helper UID `96d9acc1-4813-4108-8875-46c7c01d40a1`과 spark-6bd6의
`5a209c69-1b17-49fe-bf2c-6e3d564e8750`, container `nvidia-container-toolkit-ctr`로 한정한다. 공통 controller는
`319f3aa3-49a3-4afc-8047-4cd65c1928f7`이며 기존 `/host` readOnly mount를 확인했다. 승인 요청은
`/host/var/lib/rancher/rke2/agent/etc/containerd/config.toml` 하나를 최대1MiB로 읽어 개발 호스트 메모리에서만
검사·폐기하는 범위다. 비밀/원문 출력·파일 저장·imports 추적·runtime socket 접근·설정 변경·새 observer·GPU 실행은
포함하지 않으며 atime 갱신은 가능하다. Pod exec 권한/현재 UID/node/boot와 파일 경합은 실행 직전에 다시 확인한다.
file/path/version이 맞지 않으면 다른 위치로 확대하지 않고 중단한다. 현재 metadata나 이 요청은 해당 읽기 승인이 아니다.

O2 공개 JWKS 회전은 별도 승인 대기다. 기존 local operator/user 입력의1시간 TTL과 만료 exp만 확인했으며 서명이나
native API 인증을 이번에 검증하지 않았다. 이번 node exec/host config/DB/Secret/OIDC/제품 변경과 pytest 수집/
실행은0이다. 독립 로컬 구현 이후 남은 actual 경로는 사용자 응답이 필요하고, v0.262 이후 같은 O2 대기가 지속됐다.
첫 배포판 완료·실제 authority/회계 수용을 선언하거나 임의 SQL/token 경로로 우회하지 않는다.
