# P2 — 실제 Service DNS/TLS/client-go와 CA·주소·UID 경계

2026-10-22 / 기준 `b271b40` / v0.829 후속 / 같은 schema064·image85c34049.
[현재 상태](status.md) · [검증](../evidence/pilot-client-go-2026-10-22.json) · [직전 동일 MAC/API 재시작](pilot-same-mac-restart.md).

후속 [worker 복구](pilot-worker-recovery.md)·[검증](../evidence/pilot-worker-recovery-2026-10-22.json)에서 idle worker3 Pod를 교체했다. 아래 worker3 UID 보존은 당시 client-go 수용 범위이며, 현재 worker UID는 후속 기록을 따른다. API/Secret·Deployment spec·DB/PVC는 보존됐고 live LWS/GPU·in-flight 장애 수용은 남는다.

## 수용한 범위와 남은 범위

비특권 CPU probe에서 **같은 설치의 정상 Service DNS/8443 TLS → 설치된 공식 CLI kubeconfig/exec → 실제 kubectl v1.35.3 → 제한 discovery3종**을 수용했다. loopback 전달·임시 DNS/hosts·SNI/proxy/인증서 우회로 client-go를 통과시킨 결과가 아니다. server·CA 바이트·attempt UID를 바꾼 kubeconfig는 실제 client-go exec가 발급 전에 거절했다. 별도로 현재 native API에서 UID3종 불일치와 다른 CA의 실제 TLS 인증서 거절을 확인했다.

**Discovery는 live LWS/StatefulSet/Pod 요약이나 GPU 수용이 아니다.** advertised resource는 `pods`, `statefulsets.apps`, `leaderworkersets.leaderworkerset.x-k8s.io`이며 실제 LWS는 여전히 부재/그룹 ApiAbsent·예약 미해제다. API404/Pod 종료/fixture/discovery를 물리 반환/fence·정산 권위로 쓰지 않는다. 첫 배포판/RC는 미완료다.

## 재사용 가능한 source 검증 코드

`scripts/probe_pilot_client_go.py`는 고정 범위 manifest·public kubectl 수신/해시 검사·client 검증 함수를 제공한다. 생성/현재성/정리는 기존 installer CREATE journal, 공급 guard, UID/RV 조건부 정리를 사용한다. 새 회계/권위·SQL/package/console entrypoint/image/wheel을 추가하지 않는다. 설치별 환경 어댑터가 기존 UID/URL/Client/tunnel을 연결하며 완전 자동 수용 CLI를 완성했다고 표시하지 않는다.

Pod는 원래 workstation1/amd64·기존 imagePullPolicy Never·UID/GID10001·RuntimeDefault seccomp·cap-drop ALL·read-only root다. CPU100m request/500m limit, memory128Mi request/256Mi limit, RAM emptyDir128Mi·activeDeadline900초이며 GPU/host/PVC/Secret mount·SA token automount가 없다. 기존 runtime-egress를 선택하는 app-name label도 붙이지 않는다. 새 정책1개는 probe label만 선택해 ingress deny, 실제 CoreDNS selector/namespace의 TCP·UDP53와 같은 namespace API selector의 TCP8443만 허용한다. 기존 정책6개/Service/RBAC는 변경하지 않는다.

기존 호스트 kubectl58,601,656bytes의 v1.35.3/linux-amd64·SHA `fd31c7d7129260e608f6faf92d5984c3267ad0b5ead3bced2fe125686e286ad6`를 pin해 복사만 했다. 새 다운로드/호스트 패키지·노드 설정 변경0이다. 수신은 exclusive/no-follow0500 파일·크기/해시·부분 쓰기·fsync를 검사하며 불완전 파일을 덮지 않는다. 원래 tool161 pin은 별도로 보존한다. 기본 sandbox의 외부 파일 nobody 소유자 표시는 실제 호스트 소유자 증거가 아니어서 실제 pilot과 같은 호스트 문맥에서 확인했다.

probe에는 **짧은 원래 product user OIDC와 공개 CA만** stdin으로 공급한다. 관리자 kubeconfig·operator JWT·native reader SA·DB 자격·issuer key는 공급하지 않는다. 사용자 파일은 RAM의 소유자 private 디렉터리에 exclusive0600으로 쓰고 finally에 제거한다. fsGroup이 mkdir0700에 SGID를 상속할 수 있으므로, 같은 소유자·디렉터리·정확한0700/2700 비공개 모드만 확인한 뒤 그 RAM 디렉터리의 SGID만 제거한다. group/other 권한을 허용하거나 host mount를 chmod하지 않는다. 기존 credential 파일은 덮거나 삭제하지 않는다.

설치된 공식 `cluster access kubeconfig`가 credential 없는 JSON을 생성하고, 실제 kubectl의 exec가 공식 `exec-credential`을 호출한다. 정상 origin은 `https://gpu-platform-api.gpu-platform-pilot-release-v0580.svc.cluster.local:8443`이다. 연결/proxy override 없이 정상 CA/Host/SNI를 사용한다. 반환값은 discovery resource 이름·거절 종류만이며 MAC 원문/exec stdout을 외부 출력·파일 cache로 남기지 않는다. 필요한 ExecCredential stdout은 client-go 내부 protocol pipe로 소비하고 메모리 cache만 사용한다.

음성 사례는 (1) cluster.server의8444 변경, (2) **parseable PEM에 개행을 추가한 CA 바이트 변경**, (3) server path의 attempt UID 변경이다. CA는 client-go의 PEM parse 실패가 아니라 exec의 정확한 byte binding 거절을 측정한다. 각 비영 exit·정확한 `Exec authentication failed: invalid gateway binding or local file.`·빈 stdout을 요구한다. 연결/TLS timeout을 이 발급 전 거절로 대체하지 않는다. 실제 다른 CA 신뢰 거절은 아래 별도 native TLS 시험이다.

## 실제 환경·효과·복구

현재 주체/cluster/namespace/node UID·boot·정확한 공급 세대/Secret·Ready와 Service/기존 정책6·DNS/quota·create/exec/delete 권한을 대조했다. 제품 namespace 기본 deny와 기존 API ingress8443은 보존하고 새 CPU Pod1/정책1만 생성했다. CREATE 이력은 Session1/CreateIntent2/Created2의5event, head `bfed1a519306e5d6be0d25d587334511e61e85428e4c609140722db588b95925`다. Pod UID `d1c93a7f-9e61-4cf4-9df1-000e497d80be`, 정책 UID `bdc53bad-ec50-42d6-be93-7f19c92a44fa`였다.

원래 사용자/project/group/LWS/attempt의 진단 lease `0b4cdf6a-e976-4895-9085-73b4519f9868` 하나를 공식 request/approve/session으로 구성했다. 첫 client 실행은 fsGroup의2700 모드를 보고 **credential 파일 쓰기 전에** 중단했다. 원래 UID의 Pod/도구를 유지했고, 실제 모드2700·파일은 kubectl만 존재·Service DNS 주소10.43.143.169임을 별도 진단했다. 보정/최신 회귀 후 같은 lease·같은 Pod로 재개했으며 새 request/approval·tenant/source로 우회하지 않았다. 현재 proof를 같은 epoch로 재검증하고 필요해진 동일 session을 현재 revision으로 재구성했다. 재개의 session revision4와 client-go3종 discovery/음성3종을 수용한 뒤 **같은 lease를 공식 revoke해 Revoked**로 종료했다.

기존300초 proof/native token3600초를 무한 활성으로 보지 않는다. 실제 재개 proof의 만료는 `2026-10-22T14:16:22.103336Z`, native token 만료는 `14:14:59Z`였다. 문서 기록 시 native token은 이미 만료됐다. 다음 native 작업에는 기존 원래 SA/키·완료 부모 plan을 유지하는 **공식 세대 재공급/현재 검증**이 필요하다. 이번에 TokenRequest/키/issuer epoch를 새로 만들지는 않았다.

별도 native 시험은 같은 literal-IP endpoint/원래 reader 자격으로 전후 positive2회(회당 권한34)를 확인했다. 예상 cluster UID·namespace UID·SA UID를 로컬 검증 사본에서 각각 바꾼3사례는 실제 SSR/namespace 대조에서 `ProviderVerificationFailed`로 닫혔다. 사본을 중앙에 등록하거나 설치하지 않았다. 비-origin path 입력은 transport 전에 거절했다. 같은 native endpoint에 다른 공개 CA로 수행한 **bearer 없는 TLS handshake**는 `SSLCertVerificationError`/verify code19로 거절됐다. 원래 reader5 UID/exact RBAC는 유지했다. 이는 모든 음성 resource 요청/전체 유효 권한이나 실제 LWS root chain을 시험했다는 뜻이 아니다.

같은 lease 철회 후 임시 Pod/정책2개만 원래 UID/현재 RV로 정리하고 별도 GET 부재를 확인했다. RAM의 임시 실행 상태를 복구 백업으로 취급하지 않으며 재현용 manifest·이력은 보존했다. 기존 Ready4/API Pod b6a74479·공급 head/Secret·worker3·reader5·Service/정책6 UID/spec·원래 DB Pod/container/restart/PVC를 보존했다. 기존 verify-full TLS READ ONLY 비교기로 금융/예약/quota18테이블·원장/Credit/잔액이 원래062 백업과 같음을 확인했다. 직접 소유한 tunnel을 종료했고 host의 임시 OIDC4파일도 제거했다(서버 OIDC 철회 주장은 없음). 새 dump/수동 DB 쓰기·GPU/Unknown/Credit/slot 해제0이다.

## 최신 시험·실패·증거

최신7파일 **196수집/196 call/196통과**(신규19/기존177)·588phase·JUnit178.406초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3991 전후 동일·새 `/tmp/g110t.i3PH5hGU` fixture pidfile0·전체 프로젝트 수집/실행0이다. LOCAL TLS/새 DB/로컬 kubectl·합성 native 응답과 위 실제 pilot 증거를 구별한다. 신규19는 CPU/권한/egress 범위·입력/기존 파일 보존·같은 CLI/음성 protocol·SGID 초기화·실제 수신 child의 해시/절단/과대/재실행 거절 등을 검증한다. 기존 gateway/reader/공급의 TLS·원자 게시·현재 권한·유실/경쟁/child 재시작 회귀도 포함한다.

후보18과 이전 두 소스의195통과를 최신196에 합산/재사용하지 않는다. 첫 server dry-run은 API가 빈 ingress 배열을 생략해 생성 전에 중단됐다. renderer에서 생략 가능한 빈 필드만 제거하고 policyTypes Ingress와 strict matcher를 유지했다. 다음 실제 client의2700 실패를 재현 시험으로 추가해 소유자/비공개 경계를 유지한 초기화로 보정했다. 이 두 실패는 숨기지 않았고 기존 Pod·lease를 버리거나 회계를 수정해서 통과시키지 않았다. 초기 stdlib inspect 이름 충돌/RKE2 DNS Service 이름 어댑터·sandbox 소유자 표시·mypy bool 주석 보정도 실제 권한/제품 수용과 구별한다.

private 감사 `/tmp/gp-clientgo.YQYviyxt/audit-result.json`, SHA `1d489329ed22757c80d31e3f4ba4041ce877a86ac36f0084badec2bf46efe923`,646참조다. 직전 감사151/도구161·원래 공급/서명 원문·SQL001..064/uv.lock/원본11/동결45를 보존했다. 보존35DB 접촉0·제품 package/SQL/image/wheel 변경0이다.

최종 대조에서 구현/시험 파일이 위 최신 회귀 및 실제 수용 소스와 같고 감사646참조의 크기/해시가 유지됨을 확인했다. 변경2파일 Ruff/format·source mypy·원본11/설계 링크·OpenAPI check·diff check의6종도 통과했다. 이 검사는 전체 프로젝트 회귀 실행을 대신하지 않는다.

## 다음 필수 개발·시험

이번 정상 fixed-origin/client-go discovery·CA/주소/UID 경계와 이전 동일 MAC/API 재시작을 반복 개발하지 않는다. P1 원래 적격 물리 복구 또는 구체 위험 분리→현재 LWS UID chain/GPU/비영 중앙 정산·지원 다중노드가 남는다. P2의 **실제 LWS/StatefulSet/Pod 요약 성공**은 그 실제 실행/원래 권위 경계와 함께 수용해야 한다. 새 source/tenant/fixture/404로 과거 Gap·Unknown을 우회하지 않는다.

P3 지정 규모/시간/런타임·동시/in-flight·DB/worker 장애·외부 key/epoch 회수/custody/RPO-RTO·최종 안정 전체 회귀/runbook/RC는 남는다. 다음 native 조회의 bounded token 재공급은 기존 운영 절차이며 새 기능/별도 완료 티켓으로 세지 않는다.
