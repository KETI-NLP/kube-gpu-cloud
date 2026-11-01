# R2 노드 재접속과 승인된 scoped RBAC 교체 수용

2026-11-01 UTC · 기준 commit `7b6f9b5d` · v0.829 후속 · schema066.
[검증](../evidence/operating-r2-scoped-access-acceptance-2026-11-01.json) ·
[직전 연결 장애](operating-r2-node-outage.md) · [전체 로컬 회귀](operating-full-regression-acceptance.md).

## 완료한 실제 작업

사용자의 접속 복구 통보 뒤 workstation1의 SSH·세 노드 Ready/Lease 갱신을 확인했다.
workstation1의 현재 boot ID는 `50813e25-b22c-40a5-b9ec-5e6c9d4fc38f`다.
이전 native FD·원래 실행·S1을 새 부팅의 실행 신원이나 물리 반환 증거로 채택하지 않는다.

기존 R2 namespace/StatefulSet/PVC UID를 유지한 채 Kubernetes가 기존 DB Pod를 정리하고
새 `postgres-0 / UID054774fe-27a4-45eb-9665-d5ff3e97faf2`를 기동했다.
마지막 별도 관찰에서 R2 API·일반 worker·사용자 worker·scope worker·OIDC·DB의 **6개 Pod Ready**를 확인했다.
worker 재시작 이력은 남아 있으므로 최초 기동 restart0이나 지속 안정성·RPO/RTO 수용이 아니다.
DB Ready와 scope 읽기 성공만으로 전체 데이터 무결성·복제 복구 완료를 주장하지 않는다.
관찰 중 Longhorn DB/archive는 attached/degraded였으며 복제 수·detach·설정 변경은 수행하지 않았다.

**이미 승인된 같은 gateway ServiceAccount의 scoped10 설치·검증 → 이번 미사용 generic10 원래 UID 조건 철회**를 완료했다.
더 높은 kubeconfig나 같은 범위의 재승인은 요구하지 않았다.
기존 렌더·중앙 scope owner·catalog operator를 재사용했으며 새 정책/회계기를 만들지 않았다.

| 실제 단계 | 결과 |
| --- | --- |
| 공식 prepare | 같은 scope/승인/만료·객체·소비자 Deployment UID/spec 검사 통과·쓰기0 |
| 공식 execute | canonical scoped RBAC **POST10 / DELETE0** |
| 같은 receipt replay | 현재 scope 재검사·**POST0 / DELETE0**, 원래 새10 UID 동일 |
| 공식 verify | 같은 receipt SHA·불변 설치 이력 검증 |
| 이번 미사용 generic10 revoke | 전체 원래 UID/본문 선검사·Binding 우선·각 DELETE의 UID/RV 조건·**DELETE10** |
| 같은 revoke replay | 옛10 부재·**DELETE0 / POST0** |
| 명시 SubjectAccessReview | 같은 SA/그룹의 **8허용/8거절**·새10 UID 보존/옛10 부재 |

새 grant 이름 suffix는 `f5ad1638693d`, 철회한 원래 미사용 grant suffix는 `5d2a79eefc4f`다.
정책 차이는 GET RuntimeClass 대상 `nvidia` → `gpu-platform-scoped` 한 곳이며 나머지 대상·규칙·SA는 유지한다.
scoped 설치 receipt SHA는 `38f4e390e8415850595d1f2ff800dd615ae07b4f61368733686f07f644d7d4df`다.

임시 도우미의 어제 Pod/boot 전체 일치 조건을 RBAC의 영구 권위로 재사용하지 않았다.
현재 DB Pod의 원래 StatefulSet/template·같은 PVC/PV와 verify-full 역할 전용 연결을 확인하고,
공식 operator가 매 POST 전에 수행하는 현재 scope/승인/만료/11객체/SA/Deployment UID/spec 검사는 그대로 유지했다.
각 로컬 port-forward의 원래 프로세스 종료와 자기 inode의 임시 CA/DSN 정리를 확인했다.

## 실패한 검증과 최종 검증의 구분

처음 Rancher 경유 `kubectl auth can-i --as=...` 9개 중 관리자에게 허용되는 `nvidia GET`까지 yes가 나왔다.
`auth whoami --as=...`의 실제 신원이 SA가 아닌 `user-25cp2`인 것을 확인했다.
이 9개와 별도 초기 양성 검사를 SA 권한 수용으로 가산하지 않았다. grant 오류라고 단정하거나 권한을 넓히지 않았다.

최종 검증은 `SubjectAccessReview.spec.user`에 원래 SA를, groups에 해당 ServiceAccount/namespace/인증 그룹을 명시했다.
응답의 spec이 요청과 같은지도 검사했다. scoped RuntimeClass·허용 노드/DNS·자기 실행영역 LWS 생성/Pod 읽기/예산·정책 읽기 8개는 허용됐다.
옛 `nvidia`·workstation2·Pod 생성/exec·Secret 읽기/목록·다른 namespace LWS·PV 읽기 8개는 거절됐다.
이는 실제 authorizer의 권한 결정이며 **runtime projected token·GPU 실행·allocation/fence·정산 증거는 아니다**.

## 관련 시험과 보존

관련 5전체파일 **125수집/125실제 실행/125통과**·실패/오류/skip0·새 `/tmp` PG PID 파일0이다.
기존 gateway/network/catalog/route 생성·정리의 현재 권한·철회·경쟁·응답 유실·재시작/정확 replay·회계 보존을 로컬 fixture로 검증했다.
고정 4,699파일 SHA 전후 동일·원래 실행 exit0이다. 실제 클러스터 수용과 로컬 시험 수를 합산하지 않는다.
이미 완료한 **6ead2f77 전체33,847 수집/실제 실행/통과**는 보존하며 이번에 반복 실행하거나 관련125를 더하지 않았다.

이번 제품/공식 운영 도구/TEST/SQL 변경·image build/import·host 설치/reset/reboot·강제 Pod 삭제는 0이다.
수동 DB/PVC/Unknown/Credit 변경0·중앙 회계 경로 유지·보존35DB 시작/migrate0이다.
서비스 재기동 중의 DB 전체 불변 fingerprint나 과거 Unknown의 현재 값을 새로 검증한 것은 아니다.
SQL001..066·uv.lock·원본11/동결45·제품933/3ab와 이전186/전체58 참조 증거를 검증·보존했다.
비공개 `.local/regression-evidence/operating-r2-reconnect-20261101/audit.json`은 **113참조**를 연결하며 SHA는
`16d5c26e8d7a4ae8330d1c3cdf79c54578b3b8de10994a39f79969813959d468`이다.

## 확인된 다음 필수 구현

gateway의 새 API/worker Pod는 아직 Ready가 아니다. 로그의 실제 증거는 고정 `ValueError: gateway startup failed`이며 내부 단계 trace가 아니다.
별도 비교에서 원래 CREATE journal과 같은 UID/본문의 immutable 설정 Secret2가 보존돼 있고,
startup manifest의 옛 Pod UID2와 현재 교체 Pod UID2가 서로 다른 것을 확인했다.
현 시작 코드는 이 불일치를 자격 materialize/정상 자식 기동 전에 거절한다.
이 보장을 느슨하게 하거나 원래 설정·receipt를 덮어써서는 안 된다.

**다음 P1-O3/R2 작업은 같은 gateway의 명시적 새 설정 세대/재기동 복구 경로 구현과 시험**이다.
현재 node/boot·원래 namespace/SA/Deployment·DB/OIDC의 현재 UID/주소·원래 TLS/분리 역할을 대조하고,
원래 소비자의 실제 종료와 새 Pod 신원을 확인해 새 immutable 설정/불변 복구 이력·UID/RV CAS를 연결한다.
최초 설치의 restart0 조건과 복구의 현재성 조건을 분리하되, 실패·부분 적용·경쟁·응답 유실·재개·정확 replay에서 옛 신원 채택/의도 없는 재전송을 막는다.
현재는 이 공식 복구 경로가 미구현이므로 초기 설치 bind/activate를 그대로 재실행하지 않는다.

그 뒤 같은 Draft/scope/만료/예산·member 읽기/placement·예약 전 단일 소비자 전환,
실제 NRI/source/raw/archive/headACK/current/유실·재전송·재시작/GPU/LWS/TLS·독립 심사·기존 비영 정산/다중노드,
동일P2 공식 여정 → P3 장애/복구/runbook/RC를 수용한다. 선택 기능 확대0·첫 배포판 미완료다.
