# 전용 LWS reader의 native 인증과 제한 목록 probe

2026-10-22, v0.829 후속·기준 commit `e8112bb`. [검증](../evidence/serving-reader-native-probe-2026-10-22.json) · [현재 상태](status.md) · [필수 잔여](../handoff/sol-development/04-remaining-work.md).

## 계약과 구현

`scripts/probe_release_pilot_serving_reader.py`는 이미 공급한 전용 reader를 검증하는 공식 source 운영 명령이다. 기존 `ServingObjectProvider`의 fixed IP HTTPS/CA·자격 파일 현재성·SSR/SSAR와 기존 Installer의 파일 잠금/정확한 header·불변 CREATE 이력을 재사용한다. 토큰 발급/권한 생성/복구/채택/patch/delete·managed DB/중앙 provider 등록/활성화를 수행하지 않는다. 새 회계/SQL/상태 권위를 만들지 않는다.

기존 private0700 history의0600 DB/lock 파일이 먼저 있어야 한다. Session1/CreateIntent5/Created5의 완결된11event와 같은 receipt/target/주체·원래 UID/정확한 권한·session/body annotation을 검증한다. 불완전 이력이나 사라진 객체는 부재만으로 재CREATE하지 않는다. 원래 installer lock을 사용하는 동시 probe/공급은 서로 우회하지 않는다. operator 신원·cluster/namespace UID·kubeconfig 경로/FD 현재성 검사와5개 readback을 native probe 앞뒤에 수행한다.

provider JSON의 canonical digest를 명시하고 정확한 중앙 binding/실제 SA UID를 공급 이력과 대조한다. 토큰은 operator 자격과 별개이며 private 파일만 읽는다. 기존 provider로 **SSR→namespace UID GET2→SSAR34**를 수행하고, 고정 namespace StatefulSet/Pod LIST 각1개(limit128·continue 없음·동일 namespace·명시 목록 종류)를 읽은 다음 같은 신원/권한 검증을 반복한다. 결과는 종류/개수·검증 결과만 반환하고 원문 spec/status/credential은 출력하지 않는다. 설정 파일도 종료 전에 재검사한다. CLI 실패는 고정 코드로만 공개한다.

## 실제 개발 클러스터 수용과 한계

현재 운영자와 cluster/namespace·설치된 reader 원래 UID5개를 재확인했다. 공개 kube-system CA ConfigMap과 default/kubernetes endpoint를 GET해 native endpoint `https://10.1.92.12:6443`, CA SHA256 `9ec55674a2fd95cd13d891b6d19679e6f9dcc80c136076fbc8ab192297b44a86`을 확인했다. 해당 CA의 native TLS 접속은 unauthenticated401이었으며 operator의 제한 TokenRequest 권한도 확인했다. Rancher proxy CA와 혼동하거나 TLS 검증을 끄지 않았다.

operator bootstrap은 기존 `access-serving-reader`에 **TokenRequest1회/요청600초**만 수행했다. 원문 응답은 메모리에서 새 private `/tmp/gp-reader-auth.vYgPFnYt/reader.token`(상위0700/파일0600)으로만 공급했고 stdout/로그/커밋/다른 서비스 전송은 없다. 서버 만료는 `2026-10-22T01:44:30+00:00`, 응답 확인 시 잔여599.38975초였다. 자격 발급은 이 bootstrap이며 probe 명령 자체가 발급했다는 뜻은 아니다. 자동 재시도/장기 Secret 생성0이다.

**공식 probe 두 독립 process 모두 exit0**다. 합계 실제 SSR4·SSAR136(각 round 허용5/거절29)·namespace GET8·bounded LIST4를 완료했다. 같은 공급 head/UID/권한은 유지됐고, 두 CLI 실행 결과가 같았다. 실제 reader bearer 인증/선택된 자기 권한/빈 목록 조회 수용이며 단순 operator SAR에서 한 단계 진전이다. 목록은 StatefulSet0/Pod0이었다. operator가 별도로 원래 이름의 LWS를 GET한 결과도 부재였다. **reader로 LWS root UID graph를 읽은 증거·실제 금지 API 요청·모든 가능한 권한·중앙 provider 활성화·사용자 API/CLI 여정은 아니다.** 부재는 GPU 반환/fence 또는 Unknown 해제 근거가 아니다.

시험 후 위에서 새로 생성한 로컬 token 파일만 제거했고 원래 reader5개/활성 공급 이력은 보존했다. 파일 제거는 서버 토큰 철회가 아니며 실제 만료/개별 철회 수용도 주장하지 않는다. 두 process 재실행은 probe CLI 재시작이지 제품 API/worker 재시작 수용이 아니다.

마지막 독립 GET에서 기존 제품 Deployment4개의 UID/image ref/Ready1과 reader5개 원래 UID/정확 권한을 확인했다. DB/Secret/기존 workload/host/GPU/Unknown/회계 변경0·반입/rollout0이다. live schema/이미지 content·payload/중앙 DB binding은 이번 재조회하지 않았다. 마지막 실제062/image5947e17/867과 개발064/874를 구분한다. 기존 새 민감 dump 목적지의 자동 거절은 재시도/우회하지 않았다.

## 로컬 검증과 보존

최종 관련7파일 **201수집/201 call/201통과**(신규22·기존179)·603phase·JUnit249.990초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3955 전후 동일·새 `/tmp/g94t.69fQyova` fixture 종료 pidfile0을 확인했다.

신규22개는 정확 binding/SA UID·provider digest·누락/불완전 이력·lock 경쟁·인증 실패·목록 종류/namespace/크기/continue 거절·native 검증 중 UID/권한/annotation/부재 drift·CLI 비밀 미출력·실제 loopback TLS를 포함한다. loopback 시험의 상위 API/실행 graph·권한은 합성이며 새 /tmp PostgreSQL을 사용한다. 기존 공급/응답 유실/process 중단/reader/API-only 입력/설치 회귀도 함께 실행했다. 전체 프로젝트 수집/실행0·후보22통과는 최종201에 합산하지 않는다. 초기 ruff의 unused import/세미콜론은 최종 전에 정리했다.

정적7검사 exit0(ruff/format·스크립트1파일 module/standalone scoped mypy·design/OpenAPI/diff)이며 전체 저장소 typecheck가 아니다. 제품 package 변경0이므로 **wheel7개 SHA 그대로 재사용·재빌드0**,874payload/RECORD/metadata/deps/entrypoint 일치·새 offline 제품7/의존31/CLI27/runtime import39·도구161 불변이다. 새 명령은 source 운영 스크립트이며 wheel console entrypoint 추가 수용으로 표시하지 않는다. SQL001..064/uv.lock/원본11/동결45/직전117봉인을 보존했다.

private 감사 `/tmp/gp-reader-auth.vYgPFnYt/audit-result.json`, SHA256 `6a0b8df50661e0f00e917d8b68399a3ed394920fc95f14e2b46943c619609f81`,72참조다. 기존 공급 이력은 원래 경로에 보존했고, 이번 read-only 감사 사본은 같은 새 root의 `audit-install-history.sqlite`다. 11event/head·원래 UID는 그대로이며 원문 자격은 감사/공개 자료에 넣지 않았다.

## 재현과 다음 개발/시험

원래 공급 directory/receipt SHA/history/target/현재 operator subject와 private provider JSON을 공급한다. 명령 인자는 `--directory`, `--receipt-sha256`, `--history`, `--target`, `--expected-subject`, `--kubeconfig`, `--provider-config`, `--provider-sha256`다. 마지막 digest는 JSON의 `gpu_platform_evidence.digest`이며 비밀 원문을 출력해 계산하지 않는다. JSON은 기존 restricted-serving-reader-v1의 project/group/LWS/cluster/namespace UID·id/epoch/SA UID·fixed server/CA hash·CA/token 파일 경로 계약을 그대로 사용한다.

자격은 현재 승인 대상/전용 SA UID·native CA를 검증한 운영자가 별도로 공급한다. 이번 bootstrap은 Kubernetes TokenRequest의 기본 API audience와 expirationSeconds600을 사용했으며 원문은 private 파일에만 전달했다. 새 namespace/route 쓰기 자격·장기 Secret으로 대신하지 않는다. 이번 probe token은 제거됐으므로 같은 config를 장기 자격으로 재사용하지 않는다. 보존 RBAC/history를 다시 생성하지 않는다.

다음 P2는 **최신 backup/custody·동일 시점 복구 보호→같은 pilot 실제062→064 owner migrate/check→API-only 입력 공급/공식 CAS→중앙 provider/epoch·같은 설치 사용자 요청/승인/발급/조회·비소유자/CA/주소/UID 변경 거절·철회·제품 재시작**이다. 실제 LWS root 현재 UID chain/사용자 실행 수용도 필요하며 현재 부재를 합성 LWS로 채우거나 기존 Unknown을 우회하지 않는다. 민감 dump 목적지의 별도 권한 공백은 남지만 완료된 reader 공급/인증·OS/과거 archive 복원을 다시 반복하지 않는다.

P1 원래 source-S1/Raw/archive/headACK·현재성/독립 물리 authority·실제 GPU/LWS 비영 중앙 정산·지원 다중노드, P3 고정 규모/동시·in-flight 장애·외부 custody/RPO-RTO·최종 안정 전체 회귀는 남는다. DB35/Unknown/새 source-tenant/timeout 우회0·**첫 배포판/RC 미완료**다.
