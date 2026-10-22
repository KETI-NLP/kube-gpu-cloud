# P2 — 동일한 만료 전 MAC의 철회·API 재시작 거절 수용

2026-10-22 / 기준 `9daf034` / v0.829 후속 / 실제 schema064·image85c34049 유지.
[현재 상태](status.md) · [검증](../evidence/pilot-same-mac-restart-2026-10-22.json) · [직전 세대 재공급](pilot-reader-generation.md).

후속 [실제 fixed-origin/client-go·CA/주소/UID](pilot-client-go.md)·[검증](../evidence/pilot-client-go-2026-10-22.json)에서 정상 Service DNS/TLS/exec discovery와 경계 거절을 수용했다. 아래는 당시 동일 MAC/API-only 재시작 기록이며 실제 LWS/GPU 요약·정산·P3 수용은 여전히 남는다.

## 구현과 수용 경계

`scripts/verify_pilot_cluster_revocation.py`에 재사용 가능한 source 검증 함수 `verify`와 API-only native helper `restart_api`/`ready`를 추가했다. 새 console entrypoint나 제품 권위/회계기가 아니다. 공식 SDK Client와 원래 승인된 공급 guard/history를 사용하고 API/CLI의 현재 승인·세션·CAS·멱등 key·원자 감사 경로를 그대로 호출한다. 새 SQL/package/image/wheel·키/issuer/epoch·tenant/agent/source·GPU 실행을 만들지 않는다.

`verify(owner, operator, lease_id, attempt_id, reconnect, record)`의 절차는 다음과 같다.

1. 기존 Approved lease/Active session에서 단기 MAC를 한 번 발급해 메모리에만 유지한다. audience/lease/60초 상한을 대조하고 같은 자격으로 철회 전 인증 경로를 확인한다. 실제 native LWS가 없을 때 정확한 `503 ProviderUpstreamUnavailable`은 **인증 경로 확인만** 허용하며 live snapshot 성공으로 기록하지 않는다. 다른 인증 오류는 중단한다.
2. sanitized revoke intent를 기록한 뒤 현재 revision/새 idempotency-key로 명시 revoke한다. 응답의 같은 lease ID·증가 revision·Revoked를 요구한다. 같은 MAC가 만료 전 정확한 `403 AccessLeaseUnavailable`로 거절돼야 한다.
3. 호출자의 owned reconnect context가 API Pod 교체와 새 TLS 연결을 제공한다. 전후 Pod UID가 달라야 하며 Deployment UID/image ID는 같아야 한다. 동일 메모리 MAC로 새 API에서도 만료 전 같은403을 요구한다. 현재 Revoked/credentials_available=false와 신규 발급403도 확인한다. 마지막 확인 시각이 credential 만료보다 이른 경우만 accepted를 발행한다.

401/만료·다른403·연결/TLS 오류·503·동일 Pod·다른 image/Deployment를 철회 후 재시작 성공으로 취급하지 않는다. 자격을 새로 발급해서 동일 자격 시험으로 대체하지 않으며 원문을 출력/저장하지 않는다. `record`는 호출자가 소유한 private 저장소에 fsync하는 callback이어야 한다. 검증 결과/marker는 runtime 권한이나 물리 반환 권위가 아니다. 이 증분은 API 재시작 수용이며 DB/worker 장애나 전원 상실 수용이 아니다.

`restart_api`는 기존 `_lock`과 `_intent` 형식을 재사용한다. 원래 공급 guard로 현재 주체/대상/Secret/worker/API spec을 다시 검사하고 기존 native Ready/image/Deployment→ReplicaSet→Pod chain을 읽는다. 지정 Pod에 대한 현재 delete 권한 확인·**정확한 UID/resourceVersion DeleteOptions**의 내구 intent·효과 직전 재검사 후 DELETE를 한 번만 보낸다. Deployment spec/Secret/worker/DB는 쓰지 않는다. 기존 native Ready 검사로 새로운 Pod를 관찰한다. 기존 intent/유실 응답/관찰 기한 종료는 재DELETE 허가가 아니며 원래 UID/intent를 읽기 전용으로 조정해야 한다. 관찰 timeout을 process/Pod terminal이나 GPU 반환으로 표시하지 않는다.

이 함수들은 설치별 URL/인증 Client·소유 tunnel 환경 어댑터를 받는다. 실제 검증은 기존 고정 Host/SNI·pinned CA의 loopback 전달과 공식 CLI request/approve/session-provision, SDK revoke/조회로 수행했다. 고정8443 origin에 대한 실제 client-go 검증이나 완전 자동 설치/수용 entrypoint를 새로 완성했다고 표시하지 않는다. 원래 표준 승인 절차를 SQL/개인 회계 driver로 대체하지 않는다.

## 실제 같은 pilot 결과

현재 주체/cluster/namespace/node UID/boot·완료된 원래 공급 세대/Secret·API Ready·원래 DB Pod/container/restart·현재 Pod delete/port-forward 권한을 사전 확인했다. 기존 native token은 재발급하지 않고 만료된300초 reader proof만 공식 verify/activate로 갱신했다(같은 ID/epoch, revision9, 수용 시 proof 만료 `2026-10-22T13:42:36.458439Z`). 원래 issuer key/epoch/revision1은 보존했다. native token 만료 `14:14:59Z`와 proof 유효성을 영구 활성으로 해석하지 않는다.

원래 user/project/LWS/group/attempt에 진단 lease `2bfb2c5a-a552-439c-9546-dd2a32776db2` 하나를 공식 요청/승인/세션 구성했다. **GPU 실행이나 Unknown 우회를 위한 새 project/source가 아니다.** 기존 lease871b592e를 재활성화하거나 과거 MAC를 복원하지 않았다. 새 진단 lease는 이번 시험에서 명시 철회해 Revoked다.

동일 MAC의 만료는 `2026-10-22T13:38:39.371471+00:00`, 마지막 검증은 `2026-10-22T13:38:00.174852+00:00`로 **약39.2초가 남아 있었다.** 철회 전 native 응답은 정확한503이며 현재 LWS 요약 성공이 아니다. 철회 직후/재시작 후 같은 자격의403·새 발급403을 수용했다. 별도 자격 재발급·TTL 확대·시계 수정으로 결과를 만들지 않았다.

API Pod UID `07bd9558-f1c6-457e-9acb-eb24a29d9a15`→`b6a74479-51e1-44f3-ac99-e2554be6f288`다. Deployment UID `5d19d560-6efe-41eb-9497-25458ad4f6b6`, ReplicaSet UID `aa267332-d2fe-4a41-aacb-606de5aa0abb`와 image85c34049는 같았다. 새 Pod의 container2/init2·restart0·Ready를 native로 확인했고 새 Pod의 별도 TLS 전달을 사용했다. Pod API 교체를 GPU 프로세스 물리 종료/fence로 승격하지 않는다.

사후 Ready4·원래 공급 head/공유 및 전용 Secret UID/data·worker3 UID/spec·reader5 exact RBAC·DB Pod/container/restart/PVC를 보존했다. 기존 verify-full TLS READ ONLY 비교기로 금융/예약/quota **18테이블과 원장/Credit/잔액이 원래062 백업과 같음**을 확인했다. 중앙 reader·lease/session·자격 hash·감사 변경만 의도한 metadata 효과다. 새 dump/원본 DB 수동 SQL 쓰기·Unknown/Credit/slot 해제0이다. 원래 LWS 부재/ApiAbsent·reservation_released=false는 그대로다. 임시 OIDC 파일2개 제거·소유한 이전/새 tunnel 종료를 확인했다(파일 제거는 서버 철회가 아님).

## 시험·실패·보존

최종7파일 **198수집/198 call/198통과**(신규17/기존181)·594phase·JUnit633.707초·실패/오류/skip0·경고2·원래 pytest/driver exit0이다. source3987 전후 동일·새 `/tmp/g109t.SIQFVsWM` fixture pidfile0·전체 프로젝트 수집/실행0이다. 후보17은 합산하지 않는다. 신규17은 동일 token/비밀 미저장·정확한 거절 코드·만료 중단·Pod/image/Deployment drift·intent 저장 실패·UID/RV 조건·권한/경쟁8/응답 유실/관찰 timeout·재DELETE 거절이다. 기존 중앙 session·LWS 현재 권한/graph·LOCAL TLS/DB 재구성·reader epoch/공급 child 재시작 시험도 포함한다. 합성 native 결과는 실제 권한/물리 증거가 아니다.

설치된 kubectl의 실제 DELETE 본문 전달은 별도 localhost HTTP fixture에서 확인했다. 첫 fixture의 chunked body 처리 누락1회와 timeout query 예상 오류2회는 fixture 어댑터 실패이며 제품/pytest 실패가 아니다. 보정 후 정확한 UID/RV DeleteOptions 전달·exit0을 확인한 뒤 실제 DELETE를 진행했다. 원본35DB 접촉은 없었다.

private 감사 `/tmp/gp-mac-restart.rXOD4hpv/audit-result.json`, SHA `7f791aa53b0e4792e2294b8e45bddfecf943a60eb80fdae3855d8da6de1b7aac`,151참조다. 직전 감사223의 원문과 공급 이력·도구161·SQL001..064/uv.lock/원본11/동결45를 보존했다. 새 source 검증 코드와 시험 외 제품 package/image/wheel 변경0이다.

## 다음 필수 개발·시험

완료된 세대 공급·이번 동일 MAC/API 재시작 검증을 반복하지 않는다. P1 원래 적격 물리 복구 증거 또는 구체 위험 분리→현재 LWS UID chain/GPU/비영 중앙 정산·지원 다중노드가 남는다. 옛 signed Close/보유 FD의 공백을 새 서명·반복 검색·새 tenant/source로 채우지 않는다.

P2 실제 native 요약 성공·CA/주소/UID 교체 거절·고정 origin/client-go, P3 고정 규모/동시/in-flight·DB/worker 장애·외부 key/epoch 회수/custody·RPO-RTO·최종 안정 전체 회귀와 첫 배포판/RC는 미완료다. 이번 API-only 성공을 제품 전체 장애/복구 또는 실제 LWS/GPU 완결로 확대하지 않는다.
